"""Plays the board (frontend/board.js) and the student against a real
/ws?mode=tutor session: speaks the scripted lines as mic audio, pushes the
page photo when the student starts talking (paper-watch.js), answers the
tutor's tool calls the way the board does, "plays" the tutor's audio in
real time so the student waits for the tutor to finish, and records a
timeline of everything with timestamps.

One ``Response`` is recorded per student turn: what Gemini heard, how long
until the tutor said anything, what it said, which tools it used, page
readings and reply nudges. Response 0 is the tutor's greeting.
"""
from __future__ import annotations

import asyncio
import base64
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

OUT_RATE_BYTES = 24000 * 2  # Gemini Live audio out: 24 kHz 16-bit mono
CHUNK_MS = 100
READ_WAIT_LIMIT = 30.0  # a page reading the student is still waiting on

BOARD_TOOLS = {"showOnBoard", "drawDiagram", "showManipulative", "explainWithAnimation", "clearBoard"}
SERVER_TOOLS = {"showPracticeMenu", "givePracticeProblem", "setCourseUnit"}


@dataclass
class Timing:
    """How the student behaves in time. Scaled down in the offline test."""

    chunk_ms: int = CHUNK_MS
    realtime: bool = True  # pace mic audio at real speed
    tail_silence_ms: int = 400  # quiet after the words before the gate closes
    quiet_after_tutor: float = 2.5  # tutor done = this long with nothing new
    think_before_speaking: float = 1.0  # student pause after the tutor stops
    no_reply_limit: float = 25.0  # give up waiting for any reply after this
    max_response: float = 60.0  # give up waiting for the tutor to finish


@dataclass
class Response:
    index: int
    say: str = ""
    page: str | None = None
    page_sent: bool = False
    t_speech_start: float | None = None
    t_speech_end: float | None = None
    heard: str = ""
    t_first_output: float | None = None
    t_first_audio: float | None = None
    t_done: float | None = None
    tutor_text: str = ""
    tutor_turns: list[str] = field(default_factory=list)
    tools: list[dict] = field(default_factory=list)
    page_reads: list[dict] = field(default_factory=list)
    nudges: list[float] = field(default_factory=list)
    interrupted: bool = False
    barge_in: bool = False
    talked_over: float | None = None  # barge-in: seconds the tutor kept playing
    gave_up: str | None = None  # "no reply" / "never finished"
    errors: list[str] = field(default_factory=list)
    forbid: list[str] = field(default_factory=list)
    expect: dict = field(default_factory=dict)

    @property
    def reply_seconds(self) -> float | None:
        """Student stopped talking -> first tutor audio."""
        if self.t_first_audio is None or self.t_speech_end is None:
            return None
        return round(max(0.0, self.t_first_audio - self.t_speech_end), 2)

    @property
    def first_output_seconds(self) -> float | None:
        if self.t_first_output is None or self.t_speech_end is None:
            return None
        return round(max(0.0, self.t_first_output - self.t_speech_end), 2)

    def to_json(self) -> dict:
        out = {k: v for k, v in self.__dict__.items() if not k.startswith("_")}
        out["reply_seconds"] = self.reply_seconds
        out["first_output_seconds"] = self.first_output_seconds
        return out


class BoardClient:
    def __init__(self, ws: Any, voice: Any, timing: Timing, root: Path) -> None:
        self.ws = ws
        self.voice = voice
        self.timing = timing
        self.root = root
        self.t0 = time.monotonic()
        self.timeline: list[dict] = []
        self.responses: list[Response] = [Response(0, say="(session start)")]
        self.usage: list[dict] = []
        self._turn_usage: dict | None = None
        self.capture_id: str | None = None
        self.tools_offered: list[str] = []
        self.closed = False
        self.page: str | None = None  # path of the page under the camera now
        self.page_sent: str | None = None  # last page pushed or snapped
        self.last_activity = 0.0  # last tutor output (or tool reply)
        self.turn_open = False  # a tutor model turn has started and not ended
        self.play_until = 0.0  # when the tutor's audio finishes "playing"
        self.play_started = 0.0  # when the current stretch of tutor audio began
        self.reads_pending = 0
        self.read_deadline = 0.0  # stop waiting on page readings after this
        self.student_talking = False
        self._opened = asyncio.Event()
        self._reader: asyncio.Task | None = None

    # ---- clock and log ----

    def now(self) -> float:
        return time.monotonic() - self.t0

    def log(self, who: str, kind: str, **data: Any) -> None:
        self.timeline.append({"t": round(self.now(), 2), "who": who, "kind": kind, **data})

    @property
    def current(self) -> Response:
        return self.responses[-1]

    # ---- incoming ----

    async def start(self) -> None:
        self._reader = asyncio.create_task(self._read_loop())
        try:
            await asyncio.wait_for(self._opened.wait(), 30)
        except asyncio.TimeoutError:
            raise RuntimeError("the tutor session never opened (see server.log)") from None

    async def stop(self) -> None:
        self._finish_usage()
        try:
            await self.ws.close()
        except Exception:  # noqa: BLE001
            pass
        if self._reader is not None:
            self._reader.cancel()
            try:
                await self._reader
            except (asyncio.CancelledError, Exception):
                pass

    async def _read_loop(self) -> None:
        try:
            async for raw in self.ws:
                try:
                    msg = json.loads(raw)
                except ValueError:
                    continue
                await self.on_message(msg)
        except Exception as err:  # noqa: BLE001
            self.log("server", "socket_error", error=str(err))
        finally:
            self.closed = True
            self._opened.set()

    async def send(self, obj: dict) -> None:
        await self.ws.send(json.dumps(obj))

    async def on_message(self, msg: dict) -> None:
        kind = msg.get("type")
        resp = self.current
        if kind == "live_open":
            self.tools_offered = list(msg.get("tools") or [])
            self.log("server", "live_open", tools=self.tools_offered)
            self._opened.set()
        elif kind == "capture_open":
            self.capture_id = msg.get("sessionId")
        elif kind == "gemini":
            await self.on_model(msg.get("payload") or {})
        elif kind == "paper_read":
            self.reads_pending = max(0, self.reads_pending - 1)
            resp.page_reads.append({"t": round(self.now(), 2), "state": "read"})
            self.log("server", "page_read", text=str(msg.get("text") or "")[-400:])
        elif kind == "paper_read_status":
            state = msg.get("state")
            if state in ("timeout", "failed", "replaced"):
                self.reads_pending = max(0, self.reads_pending - 1)
            resp.page_reads.append({"t": round(self.now(), 2), "state": state, "seconds": msg.get("seconds")})
            self.log("server", "page_read_status", state=state, seconds=msg.get("seconds"))
        elif kind == "reply_nudge":
            resp.nudges.append(msg.get("seconds"))
            self.log("server", "reply_nudge", seconds=msg.get("seconds"))
        elif kind == "practice_board":
            board = msg.get("board") or {}
            self.log("server", "practice_board", board=board.get("kind"))
        elif kind in ("animation_status", "animation_ready", "animation_prebuild"):
            self.log("server", kind, **{k: v for k, v in msg.items() if k != "type" and isinstance(v, (str, int, float, bool))})
            if kind == "animation_ready":
                await self.send({"type": "animation_shown", "concept": msg.get("concept") or "", "nudge": False})
        elif kind == "error":
            resp.errors.append(str(msg.get("message")))
            self.log("server", "error", message=msg.get("message"))
        elif kind == "live_close":
            self.log("server", "live_close", reason=msg.get("reason"))
            self.closed = True

    def _tutor_output(self, audio: bool = False) -> None:
        now = self.now()
        resp = self.current
        self.last_activity = now
        if not self.turn_open:
            self.turn_open = True
            resp.tutor_turns.append("")
            if resp.tutor_text and not resp.tutor_text.endswith(" "):
                resp.tutor_text += " "  # keep separate model turns apart
        if resp.t_first_output is None and (resp.t_speech_end is not None or resp.index == 0):
            resp.t_first_output = now
        if audio and resp.t_first_audio is None and (resp.t_speech_end is not None or resp.index == 0):
            resp.t_first_audio = now

    async def on_model(self, payload: dict) -> None:
        resp = self.current
        sc = payload.get("serverContent") or {}
        heard = (sc.get("inputTranscription") or {}).get("text")
        if isinstance(heard, str) and heard:
            resp.heard += heard
        for part in (sc.get("modelTurn") or {}).get("parts") or []:
            data = (part.get("inlineData") or {}).get("data")
            if data:
                self._tutor_output(audio=True)
                now = self.now()
                if now > self.play_until + 0.3:  # a new stretch, not a chunk arriving just in time
                    self.play_started = now
                n = len(base64.b64decode(data))
                self.play_until = max(self.play_until, now) + n / OUT_RATE_BYTES
        said = (sc.get("outputTranscription") or {}).get("text")
        if isinstance(said, str) and said:
            self._tutor_output()
            resp.tutor_text += said
            resp.tutor_turns[-1] += said
        if payload.get("usageMetadata"):
            self._turn_usage = payload["usageMetadata"]
        for call in (payload.get("toolCall") or {}).get("functionCalls") or []:
            self._tutor_output()
            await self.on_tool_call(call)
        if sc.get("interrupted"):
            resp.interrupted = True
            self.play_until = self.now()
            self.log("tutor", "interrupted")
        if sc.get("turnComplete") or sc.get("interrupted"):
            if self.turn_open and resp.tutor_turns and resp.tutor_turns[-1]:
                self.log("tutor", "said", text=resp.tutor_turns[-1])
            self.turn_open = False
            self.last_activity = self.now()
            self._finish_usage()

    def _finish_usage(self) -> None:
        if self._turn_usage:
            self.usage.append(self._turn_usage)
            self._turn_usage = None

    async def on_tool_call(self, call: dict) -> None:
        name, call_id, args = call.get("name"), call.get("id"), call.get("args") or {}
        self.current.tools.append({"t": round(self.now(), 2), "name": name, "args": args})
        self.log("tutor", "tool", name=name, args=args)
        if name == "lookAtPaper":
            if self.page is None:
                res = {"ok": False, "error": "No paper camera is connected. Ask the student to describe their work or hold it up."}
            else:
                reuse = self.page == self.page_sent
                await self.send_page("paper_frame", reuse=reuse)
                res = {"ok": True, "width": 1024, "height": 1320,
                       "note": "Photo of the student's paper sent as the next image input.",
                       "reason": args.get("reason")}
            await self.send({"type": "tool_response", "id": call_id, "name": name, "response": res})
        elif name == "explainWithAnimation":
            await self.send({"type": "animation_request", "id": call_id, "name": name, "args": args})
        elif name in SERVER_TOOLS:
            await self.send({"type": "practice_request", "id": call_id, "name": name, "args": args})
        elif name in BOARD_TOOLS:
            res: dict = {"ok": True}
            if name == "drawDiagram":
                res["drawn"] = f"diagram: {args.get('title') or args.get('caption') or 'drawn'}"
            await self.send({"type": "tool_response", "id": call_id, "name": name, "response": res})
        else:
            await self.send({"type": "tool_response", "id": call_id, "name": name,
                             "response": {"ok": False, "error": f"unknown tool: {name}"}})
        self.last_activity = self.now()

    # ---- the page ----

    def _page_b64(self) -> str:
        path = Path(self.page) if self.page else None
        if path is not None and not path.is_absolute():
            path = self.root / path
        return base64.b64encode(path.read_bytes()).decode() if path else ""

    async def send_page(self, kind: str, reuse: bool = False) -> None:
        data = self._page_b64()
        msg: dict = {"type": kind, "data": data, "hires": data, "mimeType": "image/jpeg"}
        if kind == "paper_update":
            msg["nudge"] = False
        else:
            msg["reuse"] = reuse
        if not reuse:
            self.reads_pending += 1
            self.read_deadline = self.now() + READ_WAIT_LIMIT
        self.page_sent = self.page
        self.log("student", kind, page=self.page, reuse=reuse)
        await self.send(msg)

    # ---- the student ----

    async def say(self, resp: Response) -> None:
        """Speak one line: page goes out as they start (if it changed),
        audio at real speed, then the mic gate closes."""
        self.responses.append(resp)
        self.student_talking = True
        resp.t_speech_start = self.now()
        self.log("student", "say", text=resp.say)
        if self.page is not None and self.page != self.page_sent:
            resp.page_sent = True
            await self.send_page("paper_update")
        if not self.voice.speaks:
            await self.send({"type": "tts_request", "text": resp.say})
        else:
            pcm = await self.voice.pcm(resp.say)
            pcm += bytes(int(32 * self.timing.tail_silence_ms))  # 16 kHz * 2 bytes / 1000
            step = 32 * self.timing.chunk_ms
            started = time.monotonic()
            for i in range(0, len(pcm), step):
                await self.send({"type": "audio_chunk", "data": base64.b64encode(pcm[i:i + step]).decode()})
                if self.timing.realtime:
                    ahead = started + (i + step) / 32000 - time.monotonic()
                    if ahead > 0:
                        await asyncio.sleep(ahead)
            await self.send({"type": "audio_stream_end"})
        resp.t_speech_end = self.now()
        self.student_talking = False
        if resp.barge_in:
            # How long the student heard the tutor keep going over them:
            # the board only stops playback on Gemini's "interrupted", and
            # audio already sent keeps playing otherwise.
            resp.talked_over = round(max(0.0, min(self.play_until, resp.t_speech_end) - resp.t_speech_start), 2)

    async def wait_until_tutor_speaks_for(self, seconds: float, limit: float) -> bool:
        """For barge-in: wait until the tutor's audio has played ``seconds``
        (and is still playing)."""
        deadline = self.now() + limit
        while self.now() < deadline and not self.closed:
            now = self.now()
            if now < self.play_until and now - self.play_started >= seconds:
                return True
            await asyncio.sleep(0.05)
        return False

    async def wait_tutor_done(self) -> None:
        """Wait the way a student would: until the tutor has replied,
        finished talking (its audio played out) and gone quiet, with no
        page reading still on its way. Gives up after the limits."""
        resp, t = self.current, self.timing
        start = self.now()
        while not self.closed:
            now = self.now()
            replied = resp.t_first_output is not None
            if not replied and now - start >= t.no_reply_limit:
                resp.gave_up = "no reply"
                self.log("student", "gave_up", why="no reply")
                break
            if now - start >= t.max_response:
                resp.gave_up = "never finished"
                self.log("student", "gave_up", why="never finished")
                break
            quiet = now - max(self.last_activity, self.play_until) >= t.quiet_after_tutor
            if replied and quiet and not self.turn_open and (self.reads_pending == 0 or now > self.read_deadline):
                break
            await asyncio.sleep(0.05)
        resp.t_done = self.now()
