"""One live session: relays the browser's /ws messages to the live model
and back, and decides what extra notes the model gets.

server.py's ``/ws`` endpoint picks the provider and voice, opens the
model session and the optional Debug capture, then hands over to ``TutorSession.run``. Everything that
happens while the session is open lives here.

Who is doing what is kept in one record, ``SessionState``: whether the
student is talking, when they last spoke, whether the tutor is mid-turn,
which photo of the page (``PageReader.seq``) a lookAtPaper call waits
for, and whether the tutor still owes the student an answer that is
waiting on a page reading.

Things that happen in the session are announced as events, and the
helpers that care subscribe to them:

  reading_landed(text)       a photo's careful transcription is in
  student_started_talking()  the browser's mic gate opened
  tutor_turn_ended()         the tutor finished (or was cut off)

``PageReading`` turns photos into readings and decides how each reading
reaches the tutor (quiet note, request to answer, lookAtPaper answer).
``PrebuildOnReading`` feeds every reading to the animation prebuilder.
``PracticeTools`` runs practice mode (the practice tools and the board's
picker) and ``AnimationTools`` the animations (explainWithAnimation, the
prepared clip, the Tutorial button); TutorSession itself routes messages
and keeps the turn state.
tests/python/test_capture_replay.py replays the 2026-11-03 "stale page"
session through all of this and compares what the model was sent.
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from fastapi import WebSocket, WebSocketDisconnect
from google.genai import types

from .settings import env_num
from .animation_library import MatchContext, same_idea
from .animation_prebuild import (
    PREBUILD_ENABLED,
    AnimationPrebuilder,
    gemini_problem_identifier,
    prepared_note,
)
from .animations import (
    ANIMATIONS_PER_SESSION,
    AnimationStudio,
    back_note,
    failed_note,
    shown_note,
    shown_text,
    tutorial_note,
    tutorial_text,
    started_message,
)
from .paper_reader import (
    PAPER_READ_LATE_LIMIT,
    PageReader,
    answer_after_read,
    look_still_reading,
    pending_note,
    reading_note,
    tool_page_text,
)
from .curriculum import TOOL_NAME as COURSE_UNIT_TOOL_NAME
from .practice import MENU_TOOL_NAME, PROBLEM_TOOL_NAME, RESULT_TOOL_NAME, PracticeSession
from .session_capture import SessionCapture
from .tutor_mode import (
    ANIMATION_TOOL_NAME,
    BOARD_REMINDER,
    BOARD_REMINDER_TURNS,
    BOARD_SHOWN_AFTER_SPEAKING_NOTE,
    BOARD_SHOWN_NOTE,
    BOARD_TOOL_NAMES,
    SERVER_TOOL_NAMES,
    PAPER_NUDGE_TEXT,
    REPLY_NUDGE_TEXT,
    VISUAL_HELP_REMINDER,
    focus_away_text,
    focus_back_text,
    sounds_stuck,
)
from .tutor_transcript import TutorTranscript

log = logging.getLogger("python_backend.tutor_session")

# Page reading vs the live tutor (see PageReading.after_push): student
# words this close before a pushed photo count as asking about it, and
# the answer waits at most this long for the tutor's "let me look" to end.
ASKED_JUST_BEFORE = 3.0
READ_ANSWER_WAIT = 6.0
# More tutor words than this since the student spoke means it already
# answered, not just "let me take a close look"; no second answer.
ALREADY_ANSWERED_WORDS = 8


# Reply watch (TutorSession.reply_watch): the student's words were heard,
# their mic gate closed, and the live model sent nothing back for
# REPLY_WAIT seconds, so it is asked once to answer. Transcriptions can
# trail the audio, so words are looked for until REPLY_WATCH_LIMIT after
# the gate closed. REPLY_WAIT=0 turns the watch off.
REPLY_WAIT = env_num("REPLY_WAIT", 5.0)
REPLY_WATCH_LIMIT = env_num("REPLY_WATCH_LIMIT", 20.0)
REPLY_WATCH_POLL = 0.25


def _now() -> float:
    """Loop time (same clock as asyncio's), also outside a running loop."""
    try:
        return asyncio.get_running_loop().time()
    except RuntimeError:
        return time.monotonic()

PREPARED_READY_MESSAGE = (
    "The prepared animation is going on the board now. Say one short line "
    "like 'Watch this' and wait for the note that it is playing."
)

# Kick the model so it starts talking at once instead of waiting for the
# student. Auto-VAD won't fire a response on its own, so we commit a turn.
KICKOFF_TEXT = (
    "(The student just sat down. Greet them in one short sentence "
    "and ask what they are working on.)"
)

# Older live-view frames a paper_update may carry besides the latest one.
MAX_RECENT_FRAMES = 3


def recent_frames(parsed: dict) -> list[bytes]:
    """Decoded older page frames from a paper_update's "recent" list
    (base64, oldest first), at most MAX_RECENT_FRAMES of the newest.
    Anything malformed is skipped."""
    raw = parsed.get("recent")
    if not isinstance(raw, list):
        return []
    out: list[bytes] = []
    for item in raw[-MAX_RECENT_FRAMES:]:
        if not isinstance(item, str) or not item:
            continue
        try:
            out.append(base64.b64decode(item, validate=True))
        except (ValueError, TypeError):
            continue
    return out


Send = Callable[[dict], Awaitable[None]]


def _to_standard_b64(s: str) -> str:
    """URL-safe base64 (no-pad) → standard base64 with padding.

    The Python google-genai SDK serializes ``bytes`` fields via Pydantic
    v2's ``ser_json_bytes='base64'``, which emits URL-safe base64 (`-`/`_`)
    *without* padding. The browser's ``atob()`` requires standard base64
    (`+`/`/`) *with* padding — without this conversion the audio chunks
    arrive but the frontend can't decode them, so playback is silent.
    """
    pad = "=" * (-len(s) % 4)
    raw = base64.urlsafe_b64decode(s + pad)
    return base64.b64encode(raw).decode("ascii")


def _normalize_inline_data(payload: Any) -> None:
    """Walk the payload tree in-place, fixing any inlineData.data fields."""
    if isinstance(payload, dict):
        for k, v in payload.items():
            if k in ("inlineData", "inline_data") and isinstance(v, dict):
                data = v.get("data")
                if isinstance(data, str) and data and (
                    "-" in data or "_" in data or len(data) % 4 != 0
                ):
                    try:
                        v["data"] = _to_standard_b64(data)
                    except Exception:  # noqa: BLE001
                        pass  # leave as-is; frontend will skip the chunk
            else:
                _normalize_inline_data(v)
    elif isinstance(payload, list):
        for item in payload:
            _normalize_inline_data(item)


@dataclass
class SessionState:
    """Who is doing what in one live session. Changed only through the
    methods below (from the model's messages and the browser's), read
    by the page reading and animation helpers."""

    # Browser mic gate is open (audio_chunk .. audio_stream_end). The page
    # is sent as the student starts talking, so its reading often lands
    # before they have finished.
    student_talking: bool = False
    last_heard_at: float = -1e9  # loop time of the student's latest words
    # Tutor words spoken since the student's latest words. A reading that
    # lands after the tutor has already answered must not ask again, or
    # the tutor repeats itself.
    tutor_words_since_heard: int = 0
    # Tutor words in the current turn, and for each board call whether the
    # tutor had already been talking in its turn when it made it (the
    # result's note then says not to say it again).
    tutor_turn_words: int = 0
    spoke_before_call: dict[str, bool] = field(default_factory=dict)
    # Set while no tutor turn is in progress.
    tutor_idle: asyncio.Event = field(default_factory=asyncio.Event)
    # Tutor turns since the board last changed; the next page note
    # carries BOARD_REMINDER once it reaches BOARD_REMINDER_TURNS.
    turns_since_board: int = 0
    # The student's words since the tutor last finished a turn, and
    # whether they said they are stuck (sounds_stuck) with no new board
    # since: the next page note then carries VISUAL_HELP_REMINDER.
    student_words: str = ""
    struggling: bool = False
    # The student spoke while a page was being read: the tutor was told
    # to only say "let me look", so the reading must ask for the answer.
    owes_answer: bool = False
    nudge_waiting: bool = False  # paper_update nudge held until the page is read
    # Page id (PageReader.seq) whose reading the pending lookAtPaper call waits for.
    look_page: int | None = None
    # A lookAtPaper photo reused this pushed page's reading: the tool
    # answer carries it, so the push's own note stands down.
    look_reused_page: int | None = None
    anim_drawing: bool = False  # one animation in flight per session
    anim_count: int = 0
    # Loop time of the live model's latest sign of life (words, audio, a
    # tool call, a turn end), and of the student's words the reply watch
    # last nudged for (once per thing they said).
    last_tutor_activity: float = -1e9
    reply_nudged_for: float = -1e9

    def __post_init__(self) -> None:
        self.tutor_idle.set()

    # ---- from the live model's messages ----

    def heard_student(self, now: float, reading_busy: bool, text: str = "") -> None:
        self.last_heard_at = now
        self.tutor_words_since_heard = 0
        if reading_busy:
            self.owes_answer = True
        if text:
            # Transcription comes in pieces; join them so a phrase split
            # across two pieces still counts.
            self.student_words = (self.student_words + text)[-400:]
            if sounds_stuck(self.student_words):
                self.struggling = True

    def tutor_speaking(self) -> None:
        self.tutor_idle.clear()

    def tutor_said(self, text: str) -> None:
        words = len(text.split())
        self.tutor_words_since_heard += words
        self.tutor_turn_words += words

    def tutor_active(self, now: float) -> None:
        self.last_tutor_activity = now

    def reply_overdue(self, now: float, gate_closed_at: float, wait: float) -> bool | None:
        """Reply watch: True when the student's words got nothing back for
        ``wait`` seconds and should be nudged now, None while that may
        still happen (no words heard yet, or not long enough), False
        when there is nothing to do (the tutor reacted, or a new turn)."""
        if self.student_talking:
            return False  # talking again; that turn's gate close re-arms
        if self.last_heard_at <= self.last_tutor_activity:
            # Nothing heard since the tutor last reacted: the transcription
            # may still be on its way, unless the tutor reacted after the
            # gate closed (then it is answering).
            return False if self.last_tutor_activity >= gate_closed_at else None
        if self.reply_nudged_for >= self.last_heard_at or not self.tutor_idle.is_set():
            return False
        if now - max(gate_closed_at, self.last_heard_at) < wait:
            return None
        return True

    def board_used(self) -> None:
        self.turns_since_board = 0
        self.struggling = False
        self.student_words = ""

    def turn_complete(self) -> None:
        self.turns_since_board += 1
        self.student_words = ""

    def turn_over(self) -> None:
        """Turn complete or interrupted."""
        self.tutor_idle.set()
        self.tutor_turn_words = 0

    # ---- derived ----

    def asked_just_before(self, now: float) -> bool:
        """Words just before a photo ("is this right?") count as asking about it."""
        return now - self.last_heard_at < ASKED_JUST_BEFORE

    def answer_still_wanted(self) -> bool:
        """The student asked while the page was being read; should the
        reading that just landed still ask the tutor to answer?"""
        if self.tutor_words_since_heard > ALREADY_ANSWERED_WORDS:
            # The tutor answered already (more than a quick "let me take
            # a look"); asking again makes it repeat itself.
            return False
        if self.student_talking and self.tutor_idle.is_set():
            # Still mid-sentence and not answered yet: the reading is in
            # before their turn ends, so a quiet note is enough; asking for
            # an answer now would talk over them.
            return False
        return True

    def take_board_reminder(self) -> str:
        """VISUAL_HELP_REMINDER for the next page note when the student
        said they are stuck, else BOARD_REMINDER once enough plain turns
        went by."""
        if self.struggling:
            self.struggling = False
            self.turns_since_board = 0
            return "\n\n" + VISUAL_HELP_REMINDER
        if self.turns_since_board < BOARD_REMINDER_TURNS:
            return ""
        self.turns_since_board = 0
        return "\n\n" + BOARD_REMINDER


class SessionListener:
    """Base for helpers that react to session events. All no-ops."""

    def reading_landed(self, text: str) -> None:
        pass

    def student_started_talking(self) -> None:
        pass

    def tutor_turn_ended(self) -> None:
        pass


class PrebuildOnReading(SessionListener):
    """Feeds each page reading to the animation prebuilder, which works out
    the problem and draws its animation in the background."""

    def __init__(self, prebuilder: AnimationPrebuilder) -> None:
        self.prebuilder = prebuilder

    def reading_landed(self, text: str) -> None:
        self.prebuilder.see_page(text)


class TutorSession:
    """The open part of one /ws session. Built by server.ws_endpoint."""

    def __init__(
        self,
        *,
        client_ws: WebSocket,
        send: Send,
        reader: PageReader | None = None,
        studio: AnimationStudio | None = None,
        gemini_client: Any = None,
        transcript: TutorTranscript | None = None,
        learner: Any = None,
    ) -> None:
        """``learner`` is a learners.LearnerHistory: practice then skips
        what they did before and records what they do now."""
        self.client_ws = client_ws
        self.send = send
        self.studio = studio
        self.gemini_client = gemini_client
        self.transcript = transcript
        self.state = SessionState()
        self.capture: SessionCapture | None = None
        self.session: Any = None
        self.tasks: set[asyncio.Task] = set()
        self.listeners: list[SessionListener] = []
        self.paper = PageReading(self, reader) if reader is not None else None
        # Draws the current problem's animation ahead of time (needs the
        # page reader to know the problem); created once the session opens.
        self.prebuilder: AnimationPrebuilder | None = None
        # Practice mode (practice.py): course/unit picker and problems.
        self.practice = PracticeSession(learner=learner)
        self.practice_tools = PracticeTools(self)
        self.animations = AnimationTools(self)
        self.reply_watch_task: asyncio.Task | None = None

    # ---- plumbing ----

    def cap(self, method: str, *args: Any, **kwargs: Any) -> None:
        """Debug-mode prompt capture. Never allowed to break the session:
        any capture error just turns capture off."""
        if self.capture is None:
            return
        try:
            getattr(self.capture, method)(*args, **kwargs)
        except Exception:  # noqa: BLE001
            log.exception("session capture failed; turning it off")
            self.capture = None

    def spawn(self, coro) -> None:
        task = asyncio.create_task(coro)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    def emit(self, event: str, *args: Any) -> None:
        for listener in self.listeners:
            getattr(listener, event)(*args)

    async def note(self, text: str, source: str, *, reply: bool = False) -> None:
        """Text turn to the live model: a no-reply note, or with ``reply``
        a turn it answers."""
        self.cap("injected_text", text, source=source)
        await self.session.send_client_content(
            turns={"role": "user", "parts": [{"text": text}]},
            turn_complete=reply,
        )

    async def send_nudge(self, note: str | None = None) -> None:
        text = PAPER_NUDGE_TEXT if note is None else note + "\n\n" + PAPER_NUDGE_TEXT
        await self.note(text, "paper_nudge", reply=True)

    def arm_reply_watch(self) -> None:
        """The student's mic gate just closed: watch for a reply."""
        if REPLY_WAIT <= 0:
            return
        if self.reply_watch_task is not None:
            self.reply_watch_task.cancel()
        self.reply_watch_task = asyncio.create_task(self.reply_watch(_now()))
        self.tasks.add(self.reply_watch_task)
        self.reply_watch_task.add_done_callback(self.tasks.discard)

    async def reply_watch(self, gate_closed_at: float) -> None:
        """Gemini Live sometimes hears the student out and then sends
        nothing at all, no words, no tool call, no turn end, until they
        speak again (2026-11-05 capture: 18 s after "What happened?").
        If their words got nothing back for REPLY_WAIT seconds, ask the
        tutor once to answer."""
        state = self.state
        while _now() - gate_closed_at < REPLY_WATCH_LIMIT:
            overdue = state.reply_overdue(_now(), gate_closed_at, REPLY_WAIT)
            if overdue is False:
                return
            if overdue:
                state.reply_nudged_for = state.last_heard_at
                waited = round(_now() - max(gate_closed_at, state.last_heard_at), 1)
                log.info("no reply %.1f s after the student spoke; nudging the tutor", waited)
                self.cap("event", "reply_nudge", seconds=waited)
                await self.send({"type": "reply_nudge", "seconds": waited})
                await self.note(REPLY_NUDGE_TEXT, "reply_nudge", reply=True)
                return
            await asyncio.sleep(REPLY_WATCH_POLL)

    # ---- the session ----

    async def run(self, session: Any, capture: SessionCapture | None = None) -> None:
        """Kick off, relay both ways until the browser goes, then clean up."""
        self.session = session
        self.capture = capture
        if self.studio is not None and self.paper is not None and PREBUILD_ENABLED:
            self.prebuilder = AnimationPrebuilder(
                self.studio,
                gemini_problem_identifier(self.gemini_client),
                status=self.animations.prebuild_status,
                on_ready=self.animations.prepared_ready,
                meta=self.animations.meta,
                context=self.animations.match_context,
            )
            self.listeners.append(PrebuildOnReading(self.prebuilder))

        try:
            await self.note(KICKOFF_TEXT, "kickoff", reply=True)
        except Exception as err:  # noqa: BLE001
            log.exception("live kick-off send_client_content failed")
            await self.send({"type": "error", "message": f"live kick-off failed: {err}"})

        relay_task = asyncio.create_task(self.relay_from_model())
        try:
            while True:
                raw = await self.client_ws.receive_text()
                try:
                    parsed = json.loads(raw)
                except Exception:  # noqa: BLE001
                    await self.send({"type": "error", "message": "Invalid JSON"})
                    continue
                self.cap("client_message", parsed)
                try:
                    await self.on_client_message(parsed)
                except Exception as err:  # noqa: BLE001
                    await self.send({"type": "error", "message": f"Relay error: {err}"})
        except WebSocketDisconnect:
            pass
        finally:
            relay_task.cancel()
            for task in list(self.tasks):
                task.cancel()
            if self.paper is not None:
                self.paper.reader.close()
            if self.prebuilder is not None:
                self.prebuilder.close()
            try:
                await relay_task
            except (asyncio.CancelledError, Exception):
                pass
            self.cap("close")

    async def relay_from_model(self) -> None:
        """Pump live model messages to the browser.

        The Python SDK's session.receive() iterator is one-turn-at-a-time:
        it breaks after serverContent.turnComplete (google/genai/live.py).
        The JS SDK's onmessage fires for the whole session, so to mirror it
        we wrap receive() in an outer loop and re-enter it after each turn.
        An empty receive() means the socket to the model has closed."""
        try:
            while True:
                had_any = False
                async for msg in self.session.receive():
                    had_any = True
                    if isinstance(msg, dict):
                        # OpenAI adapter already yields Gemini-shaped dicts
                        # with standard base64 audio.
                        payload = msg
                    else:
                        # Typed Pydantic object; by_alias=True gives the
                        # camelCase JSON-API names the frontend reads
                        # (serverContent, modelTurn, inlineData, ...).
                        try:
                            payload = msg.model_dump(  # type: ignore[attr-defined]
                                mode="json", by_alias=True, exclude_none=True
                            )
                        except Exception:  # noqa: BLE001
                            payload = json.loads(
                                json.dumps(msg, default=lambda o: getattr(o, "__dict__", str(o)))
                            )
                        # Standard padded base64 so the browser's atob()
                        # can decode the audio (see _to_standard_b64).
                        _normalize_inline_data(payload)
                    self.cap("server_payload", payload)
                    self.on_model_message(payload)
                    await self.send({"type": "gemini", "payload": payload})
                    await self.run_server_tools(payload)
                if not had_any:
                    break
        except Exception as err:  # noqa: BLE001
            await self.send({"type": "error", "message": f"Live error: {err}"})
        finally:
            await self.send({"type": "live_close", "reason": "closed"})

    def on_model_message(self, payload: Any) -> None:
        """Who is talking, from the live model's messages: the student's
        words (input transcription), the tutor's words and its turn
        starting and ending, and board tool calls."""
        state = self.state
        tc = payload.get("toolCall") if isinstance(payload, dict) else None
        if tc:
            state.tutor_active(_now())
        board_calls = [
            fc for fc in (tc.get("functionCalls") or [] if isinstance(tc, dict) else [])
            if isinstance(fc, dict) and fc.get("name") in BOARD_TOOL_NAMES
        ]
        if board_calls:
            state.board_used()
        for fc in board_calls:
            if fc.get("id") is not None:
                state.spoke_before_call[str(fc["id"])] = state.tutor_turn_words > 0
        sc = payload.get("serverContent") if isinstance(payload, dict) else None
        if not isinstance(sc, dict):
            return
        heard = sc.get("inputTranscription")
        if isinstance(heard, dict) and str(heard.get("text") or "").strip():
            state.heard_student(
                _now(),
                self.paper is not None and self.paper.reader.busy,
                str(heard.get("text") or ""),
            )
        if sc.get("modelTurn") or sc.get("outputTranscription"):
            state.tutor_speaking()
        if sc.get("modelTurn") or sc.get("outputTranscription") or sc.get("turnComplete"):
            state.tutor_active(_now())
        said = sc.get("outputTranscription")
        if isinstance(said, dict):
            state.tutor_said(str(said.get("text") or ""))
        if sc.get("turnComplete"):
            state.turn_complete()
        if sc.get("turnComplete") or sc.get("interrupted"):
            state.turn_over()
            self.emit("tutor_turn_ended")

    async def run_server_tools(self, payload: Any) -> None:
        """Answer the tools the server runs itself (tutor_mode.TOOLS:
        explainWithAnimation, the practice tools, setCourseUnit) as soon
        as the model calls them. The browser has the same toolCall and
        only notes these in its transcript."""
        tc = payload.get("toolCall") if isinstance(payload, dict) else None
        if not isinstance(tc, dict):
            return
        for fc in tc.get("functionCalls") or []:
            if not isinstance(fc, dict) or fc.get("name") not in SERVER_TOOL_NAMES:
                continue
            name = fc["name"]
            args = fc.get("args")
            if not isinstance(args, dict):
                args = fc.get("arguments") if isinstance(fc.get("arguments"), dict) else {}
            try:
                if name == ANIMATION_TOOL_NAME:
                    await self.animations.start(fc.get("id"), args)
                else:
                    await self.practice_tools.call(fc.get("id"), name, args)
            except Exception as err:  # noqa: BLE001
                log.exception("server tool %s failed", name)
                await self.send({"type": "error", "message": f"{name} failed: {err}"})

    # ---- from the browser ----

    async def on_client_message(self, parsed: dict) -> None:
        session = self.session
        msg_type = parsed.get("type")
        if msg_type == "tts_request":
            await session.send_realtime_input(text=parsed.get("text", ""))
        elif msg_type == "audio_chunk":
            if not self.state.student_talking:
                self.state.student_talking = True
                self.emit("student_started_talking")
            data_b64 = parsed.get("data", "")
            audio_bytes = base64.b64decode(data_b64) if data_b64 else b""
            await session.send_realtime_input(
                audio={"data": audio_bytes, "mime_type": "audio/pcm;rate=16000"}
            )
        elif msg_type == "audio_stream_end":
            self.state.student_talking = False
            # Browser silence gate closed: flush the model's buffered audio
            # so the turn ends without streaming more silence.
            await session.send_realtime_input(audio_stream_end=True)
            self.arm_reply_watch()
        elif msg_type == "paper_frame":
            await self.on_look_photo(parsed)
        elif msg_type == "paper_update":
            await self.on_page_pushed(parsed)
        elif msg_type == "focus":
            await self.on_focus(parsed)
        elif msg_type in ("animation_request", "practice_request"):
            # A board page from before the server ran these tools itself
            # still sends them; the call was answered from the toolCall.
            pass
        elif msg_type == "animation_shown":
            await self.animations.shown(parsed)
        elif msg_type == "animation_back":
            await self.animations.back(parsed)
        elif msg_type == "tutorial_request":
            # The student tapped the Tutorial button (board, bottom left).
            await self.animations.play_tutorial()
        elif msg_type == "practice_pick":
            await self.practice_tools.pick(parsed)
        elif msg_type == "tool_response":
            await self.on_tool_response(parsed)
        else:
            await self.send({"type": "error", "message": f"Unknown message type: {msg_type}"})

    async def on_look_photo(self, parsed: dict) -> None:
        """lookAtPaper photo from the overhead camera, sent as a realtime
        video frame just before the matching tool_response."""
        data_b64 = parsed.get("data", "")
        if not data_b64:
            return
        mime = parsed.get("mimeType") or "image/jpeg"
        await self.session.send_realtime_input(
            video=types.Blob(data=base64.b64decode(data_b64), mime_type=mime)
        )
        if self.paper is not None:
            self.paper.look_photo(parsed, data_b64, mime)

    async def on_page_pushed(self, parsed: dict) -> None:
        """Tutor mode: the student started a response (frontend/paper-watch.js),
        so the browser pushed the page while they talk. With nudge (no
        longer sent by the board), also ask the tutor to glance at it."""
        data_b64 = parsed.get("data", "")
        nudge = bool(parsed.get("nudge"))
        if data_b64:
            image = base64.b64decode(data_b64)
            mime = parsed.get("mimeType") or "image/jpeg"
            # Older frames from the live page view (?pageFrames=N on the
            # board, default none) go in first, oldest first, so the
            # latest page is the last image the tutor sees. Only the
            # latest one is read by the page reader.
            for older in recent_frames(parsed):
                await self.push_image(older, mime)
            await self.push_image(image, mime)
            if self.paper is not None:
                await self.paper.page_pushed(parsed, data_b64, mime, nudge)
                nudge = False
        elif nudge and self.paper is not None and self.paper.reader.busy:
            # Held nudge for a page still being read.
            self.state.nudge_waiting = True
            nudge = False
        if nudge:
            await self.send_nudge()

    async def push_image(self, image: bytes, mime: str) -> None:
        """Add a page photo without asking for a reply: a realtime video
        frame on Gemini Live, a conversation image on OpenAI."""
        add_image = getattr(self.session, "add_image", None)
        if add_image is not None:
            await add_image(image, mime)
        else:
            await self.session.send_realtime_input(video=types.Blob(data=image, mime_type=mime))

    async def on_focus(self, parsed: dict) -> None:
        """Student left / came back to the tutor window (frontend/focus-watch.js)."""
        state = parsed.get("state")
        try:
            away_sec = max(0, int(parsed.get("awaySec") or 0))
        except (TypeError, ValueError):
            away_sec = 0
        if state == "away":
            text, reply = focus_away_text(away_sec), False
        elif state == "back":
            if self.transcript is not None:
                self.transcript.note_away(away_sec)
            text, reply = focus_back_text(away_sec), bool(parsed.get("noticed"))
        else:
            text, reply = None, False
        if text and (state == "away" or reply):
            await self.note(text, f"focus_{state}", reply=reply)

    async def on_tool_response(self, parsed: dict) -> None:
        """The browser ran a function call and returns the result so the
        model can carry on."""
        fr = {
            "id": parsed.get("id"),
            "name": parsed.get("name"),
            "response": parsed.get("response") or {},
        }
        if (
            fr["name"] in BOARD_TOOL_NAMES
            and fr["name"] != ANIMATION_TOOL_NAME
            and isinstance(fr["response"], dict)
            and fr["response"].get("ok")
        ):
            # Without this, Gemini Live takes the tool result as its cue to
            # start a new turn and keeps drawing and talking on its own.
            spoke = self.state.spoke_before_call.pop(str(fr["id"]), False)
            note = BOARD_SHOWN_AFTER_SPEAKING_NOTE if spoke else BOARD_SHOWN_NOTE
            fr["response"] = {**fr["response"], "note": note}
        if self.paper is not None and fr["name"] == "lookAtPaper" and self.state.look_page is not None:
            self.spawn(self.paper.answer_look(fr, self.state.look_page))
            self.state.look_page = None
        else:
            await self.session.send_tool_response(function_responses=[fr])


class _SessionPart:
    """A slice of TutorSession's work, reading the session's state and
    plumbing through ``owner``."""

    def __init__(self, owner: TutorSession) -> None:
        self.owner = owner

    @property
    def session(self) -> Any:
        return self.owner.session

    @property
    def state(self) -> SessionState:
        return self.owner.state

    @property
    def studio(self) -> AnimationStudio | None:
        return self.owner.studio

    @property
    def capture(self) -> SessionCapture | None:
        return self.owner.capture

    @property
    def prebuilder(self) -> AnimationPrebuilder | None:
        return self.owner.prebuilder

    @property
    def practice(self) -> PracticeSession:
        return self.owner.practice

    async def send(self, msg: dict) -> None:
        await self.owner.send(msg)

    async def note(self, text: str, source: str, *, reply: bool = False) -> None:
        await self.owner.note(text, source, reply=reply)

    def cap(self, method: str, *args: Any, **kwargs: Any) -> None:
        self.owner.cap(method, *args, **kwargs)

    def spawn(self, coro) -> None:
        self.owner.spawn(coro)


class PracticeTools(_SessionPart):
    """Practice mode (practice.py): the tutor's showPracticeMenu /
    givePracticeProblem / setCourseUnit calls and the student's taps on
    the board's picker."""

    async def call(self, call_id: Any, name: Any, args: dict) -> None:
        """The tutor asked for the practice picker or a problem: show it on
        the board and answer the call."""
        practice = self.practice
        assert practice is not None
        if name == MENU_TOOL_NAME:
            board, result = practice.menu(args.get("course"))
        elif name == PROBLEM_TOOL_NAME:
            board, result = practice.problem(
                args.get("unit"),
                topic=str(args.get("topic") or ""),
                difficulty=str(args.get("difficulty") or "same"),
                own_problem=str(args.get("ownProblem") or ""),
            )
        elif name == RESULT_TOOL_NAME:
            # How the practice problem went (learners.py history, mastery.py).
            board, result = practice.record_result(args.get("outcome"), args.get("hints"))
        elif name == COURSE_UNIT_TOOL_NAME:
            # AP course and unit seen on the page (curriculum.py): no board.
            board, result = practice.set_course_unit(args.get("course"), args.get("unit"))
        else:
            board, result = None, {"ok": False, "error": f"unknown tool: {name}"}
        if board is not None:
            await self.send({"type": "practice_board", "board": board})
            if name == PROBLEM_TOOL_NAME:
                self.owner.animations.board_problem_shown()
        self.cap("event", "practice", tool=str(name), ok=bool(result.get("ok")))
        await self.session.send_tool_response(
            function_responses=[{"id": call_id, "name": name, "response": result}]
        )

    async def pick(self, parsed: dict) -> None:
        """The student tapped the practice picker on the board: show the
        next board and tell the tutor (it answers)."""
        practice = self.practice
        assert practice is not None
        if parsed.get("back") or parsed.get("open"):
            board, result = practice.menu()
            picked = "Courses" if parsed.get("open") else "Other courses"
            result = {**result, "opened": True} if parsed.get("open") else {**result, "back": True}
        elif parsed.get("unit"):
            board, result = practice.problem(parsed.get("unit"))
            unit = practice.catalog.units.get(str(parsed.get("unit")))
            picked = unit.name if unit is not None else str(parsed.get("unit"))
        else:
            board, result = practice.menu(parsed.get("course"))
            picked = practice.course.name if practice.course is not None else str(parsed.get("course"))
        if parsed.get("pending") and result.get("ok"):
            # Picked from the Courses menu before Start (board.js sends it
            # once the greeting is over).
            result = {**result, "pending": True}
        if board is not None:
            await self.send({"type": "practice_board", "board": board})
            if parsed.get("unit"):
                self.owner.animations.board_problem_shown()
        self.cap("event", "practice_pick", picked=picked, ok=bool(result.get("ok")))
        await self.note(practice.pick_note(picked, result), "practice_pick", reply=True)


class AnimationTools(_SessionPart):
    """explainWithAnimation, the prepared (prebuilt) animation, the
    Tutorial button and the notes the tutor gets when a clip plays."""

    async def shown(self, parsed: dict) -> None:
        # The board is playing it. Have the tutor talk it through
        # now, or just note it if someone is talking.
        concept = str(parsed.get("concept") or "").strip()[:300]
        reply = bool(parsed.get("nudge"))
        if parsed.get("by") == "student":
            text = tutorial_text(concept) if reply else tutorial_note(concept)
        else:
            text = shown_text(concept) if reply else shown_note(concept)
        await self.note(text, "animation_shown", reply=reply)

    async def back(self, parsed: dict) -> None:
        # The clip ended and the student tapped "Back to the problem":
        # the board shows their problem again.
        concept = str(parsed.get("concept") or "").strip()[:300]
        await self.note(back_note(concept), "animation_back")


    def match_context(self) -> MatchContext | None:
        """Course, unit and board problem, so animations are matched to
        the problem's core idea (animation_library.MatchContext)."""
        practice = self.practice
        if practice is None:
            return None
        course_id = course = unit_name = problem = ""
        current = practice.current or {}
        unit = practice.catalog.units.get(str(current.get("unit") or "")) if current else None
        if practice.course is not None:
            course_id, course = practice.course.id, practice.course.name
        if unit is not None:
            unit_name = unit.name
        problem = str(current.get("problem") or "")
        level = practice.course_level
        if level is not None:
            # setCourseUnit (or the practice pick): the CED unit, e.g.
            # "AP Calculus AB and BC, Unit 2: Differentiation..."
            course_id = course_id or level.course.id
            unit_name = level.label
        ctx = MatchContext(course_id, course, unit_name, problem)
        return ctx or None

    async def prebuild_status(self, msg: dict) -> None:
        """Prepared-animation progress to the Debug panel, and into the
        capture so a session can be checked afterwards."""
        self.cap("event", "animation_prebuild", **{k: v for k, v in msg.items() if k != "type"})
        await self.send(msg)

    def board_problem_shown(self) -> None:
        """A practice problem is on the board: the prebuilder prepares its
        animation from it, not from the student's working on the page."""
        practice = self.practice
        if self.prebuilder is None or practice is None or not practice.current:
            return
        self.prebuilder.see_board_problem(str(practice.current.get("problem") or ""))

    def meta(self) -> dict:
        """What the session knows for a saved animation's record
        (animation_store.py): Debug capture id, practice course and unit."""
        meta: dict = {}
        if self.capture is not None:
            meta["session_id"] = getattr(self.capture, "session_id", "") or ""
        practice = self.practice
        if practice is not None:
            current = practice.current or {}
            unit = practice.catalog.units.get(str(current.get("unit") or "")) if current else None
            if unit is not None:
                meta["unit"] = unit.name
            course = practice.course
            if course is not None:
                meta["course"] = course.name
                meta["course_id"] = course.id
        return meta

    async def prepared_ready(self, problem: Any) -> None:
        # Quietly let the tutor know it can offer the animation.
        await self.note(prepared_note(problem.concept), "animation_prepared")

    async def play_tutorial(self) -> None:
        """Play the current problem's ready clip because the student tapped
        Tutorial. The button only shows for a clip the prebuilder judged an
        exact fit (library/saved match or drawn for this problem). Replays
        are fine; the tutor won't offer it again (``shown``)."""
        prebuilder = self.prebuilder
        problem = prebuilder.prepared() if prebuilder is not None else None
        if (
            self.studio is None
            or problem is None
            or problem.state != "ready"
            or not self.studio.has_video(problem.key)
        ):
            await self.send({"type": "tutorial", "available": False})
            return
        problem.shown = True
        result = await prebuilder.result(problem)
        if not result.ok:
            await self.send({"type": "tutorial", "available": False})
            return
        why = f"student tapped Tutorial: {problem.concept}"
        if problem.why:
            why += f" ({problem.why})"
        msg = {
            "type": "animation_ready",
            "url": result.url,
            "concept": problem.concept,
            "cached": True,
            "tutorial": True,
            "why": why[:400],
        }
        if result.library_id:
            msg["clip"] = result.library_id
        critic = problem.critic or result.critic_text
        if critic:
            msg["critic"] = critic
        self.cap("event", "animation", concept=problem.concept, clip=result.library_id or result.key, why=why[:400],
                 **({"critic": critic} if critic else {}))
        await self.send(msg)  # the browser answers with animation_shown (by student)

    async def make(self, concept: str, job: Any, paused: bool = False, why: str = "") -> None:
        # Runs while the conversation goes on; the board plays the video
        # when it is ready, the tutor hears back by note.
        try:
            result = await job
        except Exception as err:  # noqa: BLE001
            log.exception("animation failed")
            result = None
            error = str(err)
        else:
            error = result.error
        finally:
            if paused and self.prebuilder is not None:
                self.prebuilder.resume()  # the prepared one carries on
        self.state.anim_drawing = False
        if result is not None and result.ok:
            msg = {"type": "animation_ready", "url": result.url, "concept": concept, "cached": result.cached}
            reason = "; ".join(x for x in (why, result.why) if x)
            if result.library_id:
                msg["clip"] = result.library_id
            if reason:
                msg["why"] = reason[:400]
            critic = result.critic_text or (self.studio.critic_text(result.key) if self.studio is not None else "")
            if critic:
                msg["critic"] = critic
            self.cap("event", "animation", concept=concept, clip=result.library_id or result.key, why=reason[:400],
                     **({"critic": critic} if critic else {}))
            await self.send(msg)
            return  # the browser answers with animation_shown
        await self.send({"type": "animation_status", "state": "failed", "concept": concept, "error": error})
        await self.note(failed_note(concept), "animation_failed")

    async def start(self, call_id: Any, args: dict) -> None:
        state, prebuilder = self.state, self.prebuilder
        concept = str(args.get("concept") or "").strip()[:300]
        plan = str(args.get("plan") or "").strip()[:800]
        avoid = str(args.get("avoid") or "").strip()[:400]
        # usePrepared: play the one drawn ahead for this problem.
        prepared = None
        why = ""
        if args.get("usePrepared") is True and prebuilder is not None:
            prepared = prebuilder.prepared()
            if prepared is not None and concept and not same_idea(concept, prepared.concept):
                # The tutor wants a different idea than the one prepared
                # (2026-11-05: asked for the power rule, the prepared clip
                # was about the additive identity): make the asked-for one.
                why = f"prepared clip was about {prepared.concept!r}, not {concept!r}, so not used"
                log.info("[animations] %s", why)
                prepared = None
            elif prepared is not None:
                why = f"prepared for this problem: {prepared.concept}"
                if prepared.why:
                    why += f" ({prepared.why})"
        if self.studio is None:
            response = {"ok": False, "error": "Animations are not available here; use showOnBoard."}
        elif prepared is not None and prepared.shown:
            response = {
                "ok": False,
                "error": "The prepared animation was already shown for this problem; use showOnBoard.",
            }
        elif not concept and prepared is None:
            response = {"ok": False, "error": "concept is empty"}
        elif state.anim_drawing:
            response = {"ok": False, "error": "An animation is already being drawn; wait for its note."}
        elif prepared is None and state.anim_count >= ANIMATIONS_PER_SESSION:
            # A prepared one is already drawn (or being drawn) in the
            # background, so it costs nothing extra and isn't capped.
            response = {"ok": False, "error": "No more animations this session; use showOnBoard."}
        elif prepared is not None:
            state.anim_drawing = True
            prepared.shown = True
            ready = prepared.state == "ready"
            response = {
                "ok": True,
                "status": "ready" if ready else "drawing",
                "message": PREPARED_READY_MESSAGE if ready else started_message(),
            }
            if not ready:
                await self.send({"type": "animation_status", "state": "drawing", "concept": prepared.concept})
            self.spawn(self.make(prepared.concept, prebuilder.result(prepared), why=why))
        else:
            state.anim_drawing = True
            state.anim_count += 1
            response = {"ok": True, "status": "drawing", "message": started_message()}
            await self.send({"type": "animation_status", "state": "drawing", "concept": concept})
            # Don't make the student wait behind a background build.
            paused = prebuilder is not None and prebuilder.pause_for_live()
            meta = {**self.meta(), "source": "live"}
            job = self.studio.make(concept, plan, avoid, meta=meta, context=self.match_context())
            self.spawn(self.make(concept, job, paused, why=why))
        await self.session.send_tool_response(
            function_responses=[{"id": call_id, "name": ANIMATION_TOOL_NAME, "response": response}]
        )


class PageReading:
    """Tutor mode: reads each paper photo with a full vision model (see
    paper_reader) and decides how the reading reaches the live tutor.

    Photos come two ways: pushed by the board as the student starts
    talking (``page_pushed``) and taken for a lookAtPaper call
    (``look_photo`` then ``answer_look``). When a reading lands it is
    announced as ``reading_landed``."""

    def __init__(self, owner: TutorSession, reader: PageReader) -> None:
        self.owner = owner
        self.reader = reader
        self.state = owner.state
        self.landed_seq = 0  # newest photo whose reading went in

    async def page_pushed(self, parsed: dict, data_b64: str, mime: str, nudge: bool) -> None:
        owner, state = self.owner, self.state
        seq = self.reader.start(base64.b64decode(parsed.get("hires") or data_b64), mime)
        state.nudge_waiting = state.nudge_waiting or nudge
        if state.asked_just_before(asyncio.get_running_loop().time()):
            state.owes_answer = True
        # Hold judging until the reading lands.
        await owner.note(pending_note(), "paper_read_pending")
        owner.spawn(self.after_push(seq))

    def look_photo(self, parsed: dict, data_b64: str, mime: str) -> None:
        if parsed.get("reuse") and self.reader.reusable:
            # Same page as the photo pushed as the student started talking:
            # use (or wait for) that reading instead of starting over, which
            # cost the 2026-11-03 session several seconds per look.
            self.state.look_page = self.state.look_reused_page = self.reader.seq
            self.owner.cap("event", "paper_read", state="reused")
        else:
            self.state.look_page = self.reader.start(
                base64.b64decode(parsed.get("hires") or data_b64), mime
            )

    async def read_page(self, seq: int) -> tuple[str | None, bool]:
        """Wait for photo ``seq``'s reading: (text, late). A reading slower
        than PAPER_READ_TIMEOUT is still waited for, up to
        PAPER_READ_LATE_LIMIT more, so it can go in when it lands instead
        of being dropped. A reading kept going after a newer photo came
        (see PageReader) is waited for too and comes back as "older".
        Reports how it went to the Debug panel and the capture."""
        reader, send = self.reader, self.owner.send
        text = await reader.result(seq=seq)
        late = False
        if text is None and reader.running(seq):
            late = True
            if reader.is_latest(seq):
                await send({"type": "paper_read_status", "state": "slow"})
            text = await reader.result(timeout=PAPER_READ_LATE_LIMIT, seq=seq)
        if not reader.is_latest(seq):
            state = "older" if text else "replaced"
        elif text:
            state = "late" if late else "done"
        elif reader.running(seq):
            state = "timeout"
        else:
            state = "failed"
        status = {"type": "paper_read_status", "state": state}
        seconds = reader.seconds(seq)
        if state != "replaced" and seconds is not None and not reader.running(seq):
            status["seconds"] = round(seconds, 1)
        if state == "failed" and reader.error(seq):
            status["error"] = reader.error(seq)
        if state != "done":
            await send(status)
        self.owner.cap("event", "paper_read", **{k: v for k, v in status.items() if k != "type"})
        return text, late

    async def landed(self, text: str | None) -> None:
        """A current reading is in: tell the listeners and the board."""
        if text:
            self.owner.emit("reading_landed", text)
            await self.owner.send({"type": "paper_read", "text": text})

    async def answer_when_idle(self, text: str | None) -> None:
        # Let "let me take a look" finish before the answer.
        try:
            await asyncio.wait_for(self.state.tutor_idle.wait(), READ_ANSWER_WAIT)
        except asyncio.TimeoutError:
            pass
        follow = answer_after_read(text) + self.state.take_board_reminder()
        await self.owner.note(follow, "paper_read_answer", reply=True)

    async def after_push(self, seq: int) -> None:
        # Add the reading as a no-reply note; a held nudge goes in the same
        # turn so the tutor comments on what is written. If the student
        # asked meanwhile (the tutor only said "let me look"), the reading
        # comes with a request to answer.
        owner, state = self.owner, self.state
        try:
            text, _late = await self.read_page(seq)
            if not self.reader.is_latest(seq):
                # A newer photo came while this one was being read. Its
                # reading follows; until then this one is the freshest
                # the tutor has, so it goes in as a quiet note.
                if text and seq > self.landed_seq:
                    self.landed_seq = seq
                    owner.emit("reading_landed", text)
                    await owner.send({"type": "paper_read", "text": text})
                    await owner.note(reading_note(text), "paper_read")
                return
            self.landed_seq = seq
            if state.look_reused_page == seq:
                return  # lookAtPaper's answer carries this reading
            if text:
                owner.emit("reading_landed", text)
            nudge, state.nudge_waiting = state.nudge_waiting, False
            asked, state.owes_answer = state.owes_answer, False
            note = reading_note(text) if text else None
            if text:
                await owner.send({"type": "paper_read", "text": text})
            asked = asked and state.answer_still_wanted()
            if asked:
                await self.answer_when_idle(text)
            elif nudge:
                await owner.send_nudge(note)
            elif note:
                await owner.note(note + state.take_board_reminder(), "paper_read")
        except Exception as err:  # noqa: BLE001
            log.exception("paper reading relay failed")
            await owner.send({"type": "error", "message": f"Paper reading: {err}"})

    async def answer_look(self, fr: dict, seq: int) -> None:
        # lookAtPaper: wait for the reading, then answer the call with it,
        # so the tutor reads the page in this same turn. A slow reading:
        # answer the call at once with "still reading" (the tutor says it
        # is still looking instead of guessing from the photo), then hand
        # the reading over with a request to answer as soon as it lands.
        owner, reader, session = self.owner, self.reader, self.owner.session
        try:
            text = await reader.result()
            if text is None and reader.is_latest(seq) and reader.busy:
                slow = {**fr, "response": {**fr["response"], "page_text": look_still_reading()}}
                await session.send_tool_response(function_responses=[slow])
                self.state.owes_answer = False
                text, _late = await self.read_page(seq)
                if not reader.is_latest(seq):
                    # A newer photo's reading takes over, and so does the
                    # answer promised by "still looking": without this the
                    # newer reading went in as a quiet note and the tutor
                    # never came back (2026-11-05 capture, 44 s of silence).
                    self.state.owes_answer = True
                    return
                self.landed_seq = max(self.landed_seq, seq)
                await self.landed(text)
                await self.answer_when_idle(text)
                return
            if text and reader.is_latest(seq):
                self.landed_seq = max(self.landed_seq, seq)
                owner.emit("reading_landed", text)
                owner.cap("injected_text", tool_page_text(text), source="paper_read")
                fr = {**fr, "response": {**fr["response"], "page_text": tool_page_text(text)}}
                await owner.send({"type": "paper_read", "text": text})
            elif reader.is_latest(seq):
                owner.cap("event", "paper_read", state="failed", error=reader.last_error)
                await owner.send({"type": "paper_read_status", "state": "failed", "error": reader.last_error})
            await session.send_tool_response(function_responses=[fr])
            self.state.owes_answer = False  # the tool answer covers it
        except Exception as err:  # noqa: BLE001
            await owner.send({"type": "error", "message": f"Relay error: {err}"})
