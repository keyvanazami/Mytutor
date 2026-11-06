"""Prompt-interaction capture for live sessions (debug mode only).

When the board's debug panel is open at Start, the browser connects with
``/ws?...&capture=1`` and the relay records the session as JSON Lines in
``<SESSION_CAPTURE_DIR>/<session_id>.jsonl`` (default ``data/captures``),
with lookAtPaper photos saved next to it in ``<session_id>/``. The file is
meant as raw material for automatic prompt optimization (APO) and for
session reports, so each line is self-describing:

* ``session_start``: schema, ids, mode, provider, model, and the full
  prompt (system instruction, tool declarations, kick-off text) with a
  short ``prompt_version`` hash so runs can be grouped by prompt.
* ``turn``: one model turn. What the student said (input transcription,
  plus any text the relay injected), what the tutor said (output
  transcription), tool calls with their args and the browser's responses,
  board actions, photo references, timings and token usage. ``feedback``
  is left ``null`` for a later labelling or scoring pass.
* ``session_end``: totals and why it ended.

Audio is never stored; transcripts stand in for it.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

SCHEMA = "mytutor.capture/v1"
BOARD_TOOLS = ("showOnBoard", "clearBoard")
PHOTO_TOOL = "lookAtPaper"

_SESSION_ID_RE = re.compile(r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}$")


def capture_dir() -> Path:
    return Path(os.environ.get("SESSION_CAPTURE_DIR") or "data/captures")


def is_valid_session_id(session_id: str) -> bool:
    return bool(_SESSION_ID_RE.match(session_id or ""))


def tools_to_json(tools: Iterable[Any] | None) -> list[dict]:
    """Function declarations as plain dicts (Gemini ``types.Tool`` or dicts)."""
    out: list[dict] = []
    for tool in tools or []:
        if isinstance(tool, dict):
            out.append(tool)
            continue
        for fd in getattr(tool, "function_declarations", None) or []:
            out.append(fd.model_dump(mode="json", exclude_none=True))
    return out


def prompt_version(system_instruction: str | None, tools: list[dict]) -> str:
    """Stable 12-hex hash of the system instruction + tool declarations."""
    canon = json.dumps(
        {"system_instruction": system_instruction or "", "tools": tools},
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:12]


class SessionCapture:
    """Accumulates one live session's turns and appends them as JSONL.

    Feed it what crosses the relay: ``client_message`` for each browser
    message, ``server_payload`` for each Gemini-shaped model message, and
    ``injected_text`` for text the server sends as a user turn. Writes
    are small synchronous appends; one session produces a few KB a minute.
    """

    def __init__(
        self,
        *,
        mode: str,
        provider: str,
        model: str | None,
        system_instruction: str | None,
        tools: Iterable[Any] | None,
        directory: str | os.PathLike[str] | None = None,
        clock: Callable[[], float] = time.monotonic,
        session_id: str | None = None,
    ) -> None:
        now = datetime.now(timezone.utc)
        self.session_id = session_id or f"{now:%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:6]}"
        self.dir = Path(directory) if directory else capture_dir()
        self.path = self.dir / f"{self.session_id}.jsonl"
        self.photo_dir = self.dir / self.session_id
        self._clock = clock
        self._t0 = clock()
        self.turns = 0
        self.photos = 0
        self._turn: dict | None = None
        self._turn_done = False
        self._pending_photo: dict | None = None
        self._user_end_ms: int | None = None
        tools_json = tools_to_json(tools)
        self.prompt_version = prompt_version(system_instruction, tools_json)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._write(
            {
                "type": "session_start",
                "schema": SCHEMA,
                "session_id": self.session_id,
                "started_at": now.isoformat(),
                "mode": mode,
                "provider": provider,
                "model": model,
                "prompt_version": self.prompt_version,
                "prompt": {
                    "system_instruction": system_instruction,
                    "tools": tools_json,
                },
            }
        )

    # ---------- helpers ----------

    def _ms(self) -> int:
        return int(round((self._clock() - self._t0) * 1000))

    def _write(self, record: dict) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def _open_turn(self) -> dict:
        # Content after a finished turn starts the next one.
        if self._turn is not None and self._turn_done:
            self._flush()
        if self._turn is None:
            self._turn = {
                "type": "turn",
                "session_id": self.session_id,
                "turn": self.turns + 1,
                "t_start_ms": self._ms(),
                "t_user_end_ms": self._user_end_ms,
                "t_first_audio_ms": None,
                "t_end_ms": None,
                "user": {"text": "", "injected": [], "photos": []},
                "tutor": {"text": "", "tool_calls": []},
                "board": [],
                "interrupted": False,
                "usage": None,
                "feedback": None,
            }
            self._user_end_ms = None
            self._turn_done = False
        return self._turn

    def _pending_calls(self) -> list[dict]:
        if self._turn is None:
            return []
        return [c for c in self._turn["tutor"]["tool_calls"] if c["response"] is None]

    def _flush(self) -> None:
        turn = self._turn
        if turn is None:
            return
        self._turn = None
        self._turn_done = False
        if turn["t_end_ms"] is None:
            turn["t_end_ms"] = self._ms()
        first, user_end = turn["t_first_audio_ms"], turn["t_user_end_ms"]
        turn["latency_ms"] = first - user_end if first is not None and user_end is not None else None
        turn["user"]["text"] = turn["user"]["text"].strip()
        turn["tutor"]["text"] = turn["tutor"]["text"].strip()
        self.turns += 1
        turn["turn"] = self.turns
        self._write(turn)

    # ---------- inputs ----------

    def injected_text(self, text: str, *, source: str) -> None:
        """Text the relay sent as a user turn (kick-off, widget answers)."""
        if text:
            self._open_turn()["user"]["injected"].append({"source": source, "text": text})

    def event(self, kind: str, **data: Any) -> None:
        """A relay-side happening the model never sees (e.g. how a page
        reading went), written as its own line so the turns stay as is."""
        self._write({"type": "event", "session_id": self.session_id, "t_ms": self._ms(), "kind": kind, **data})

    def client_message(self, msg: dict) -> None:
        kind = msg.get("type")
        if kind == "audio_stream_end":
            if self._turn is not None and self._turn_done:
                self._flush()
            turn = self._turn
            if turn is not None and turn["t_first_audio_ms"] is None and not turn["tutor"]["text"]:
                # The student's transcription already opened this turn.
                turn["t_user_end_ms"] = self._ms()
            else:
                self._user_end_ms = self._ms()
        elif kind == "tts_request":
            self.injected_text(str(msg.get("text") or ""), source="tts_request")
        elif kind == "paper_frame":
            self._pending_photo = self._save_photo(msg)
        elif kind == "paper_update":
            # Pushed as the student started talking (frontend/paper-watch.js): it is
            # what the model sees for the next thing the student says.
            photo = self._save_photo(msg)
            if photo is not None:
                photo["source"] = "paper_watch"
                recent = msg.get("recent")
                if isinstance(recent, list) and recent:
                    photo["older_frames"] = len(recent)  # sent before it, not saved
                self._open_turn()["user"]["photos"].append(photo)
        elif kind == "tool_response":
            self._tool_response(msg)

    def _save_photo(self, msg: dict) -> dict | None:
        try:
            data = base64.b64decode(msg.get("data") or "")
        except Exception:  # noqa: BLE001
            return None
        if not data:
            return None
        self.photos += 1
        name = f"photo-{self.photos:03d}.jpg"
        self.photo_dir.mkdir(parents=True, exist_ok=True)
        (self.photo_dir / name).write_bytes(data)
        photo = {
            "file": f"{self.session_id}/{name}",
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "mime_type": msg.get("mimeType") or "image/jpeg",
            "t_ms": self._ms(),
        }
        # The plain camera view the page was found in (Debug capture
        # only, frontend/board.js withCameraView): saved beside it.
        try:
            camera = base64.b64decode(msg.get("camera") or "")
        except Exception:  # noqa: BLE001
            camera = b""
        if camera:
            cam_name = f"camera-{self.photos:03d}.jpg"
            (self.photo_dir / cam_name).write_bytes(camera)
            photo["camera_file"] = f"{self.session_id}/{cam_name}"
        return photo

    def _tool_response(self, msg: dict) -> None:
        call_id, name = msg.get("id"), msg.get("name")
        turn = self._turn
        call = None
        if turn is not None:
            for c in turn["tutor"]["tool_calls"]:
                if c["response"] is None and (c["id"] == call_id or (call_id is None and c["name"] == name)):
                    call = c
                    break
        if call is None:
            # Response for a call we never saw (or its turn was flushed).
            call = {"id": call_id, "name": name, "args": None, "t_ms": None, "response": None}
            self._open_turn()["tutor"]["tool_calls"].append(call)
            turn = self._turn
        call["response"] = msg.get("response") or {}
        call["t_response_ms"] = self._ms()
        if name == PHOTO_TOOL and self._pending_photo is not None:
            call["photo"] = self._pending_photo
            turn["user"]["photos"].append(self._pending_photo)
            self._pending_photo = None
        if self._turn_done and not self._pending_calls():
            self._flush()

    def server_payload(self, payload: dict) -> None:
        if not isinstance(payload, dict):
            return
        sc = payload.get("serverContent") or {}
        calls = (payload.get("toolCall") or {}).get("functionCalls") or []
        usage = payload.get("usageMetadata")
        if not (sc or calls or usage):
            return
        turn = self._open_turn()
        for part in (sc.get("modelTurn") or {}).get("parts") or []:
            if (part.get("inlineData") or {}).get("data") and turn["t_first_audio_ms"] is None:
                turn["t_first_audio_ms"] = self._ms()
            if isinstance(part.get("text"), str) and not part.get("thought"):
                turn["tutor"]["text"] += part["text"]
        out_t = (sc.get("outputTranscription") or {}).get("text")
        if isinstance(out_t, str):
            turn["tutor"]["text"] += out_t
        in_t = (sc.get("inputTranscription") or {}).get("text")
        if isinstance(in_t, str):
            turn["user"]["text"] += in_t
        for fc in calls:
            name = fc.get("name")
            args = fc.get("args") or {}
            turn["tutor"]["tool_calls"].append(
                {"id": fc.get("id"), "name": name, "args": args, "t_ms": self._ms(), "response": None}
            )
            if name in BOARD_TOOLS:
                turn["board"].append({"tool": name, "t_ms": self._ms(), **args})
        if usage:
            turn["usage"] = usage
        if sc.get("interrupted"):
            turn["interrupted"] = True
        if sc.get("turnComplete") or sc.get("interrupted"):
            turn["t_end_ms"] = self._ms()
            self._turn_done = True
            if not self._pending_calls():
                self._flush()

    def close(self, reason: str = "closed") -> None:
        self._flush()
        self._write(
            {
                "type": "session_end",
                "session_id": self.session_id,
                "ended_at": datetime.now(timezone.utc).isoformat(),
                "duration_ms": self._ms(),
                "turns": self.turns,
                "photos": self.photos,
                "reason": reason,
            }
        )


def list_captures(directory: str | os.PathLike[str] | None = None) -> list[dict]:
    """Summaries of captured sessions, newest first."""
    root = Path(directory) if directory else capture_dir()
    if not root.is_dir():
        return []
    out = []
    for path in sorted(root.glob("*.jsonl"), reverse=True):
        summary: dict[str, Any] = {"session_id": path.stem, "bytes": path.stat().st_size, "turns": 0}
        try:
            with path.open(encoding="utf-8") as f:
                for line in f:
                    rec = json.loads(line)
                    if rec.get("type") == "session_start":
                        for k in ("started_at", "mode", "provider", "model", "prompt_version"):
                            summary[k] = rec.get(k)
                    elif rec.get("type") == "turn":
                        summary["turns"] += 1
                    elif rec.get("type") == "session_end":
                        summary["ended_at"] = rec.get("ended_at")
        except (OSError, json.JSONDecodeError):
            summary["error"] = "unreadable"
        out.append(summary)
    return out
