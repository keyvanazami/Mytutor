"""What happened in one blackboard tutor session (``/ws?mode=tutor``).

The WS relay feeds every Gemini-shaped server message through
``TutorTranscript.observe_server``. It keeps the spoken turns (student and tutor
transcriptions, merged per turn), the board writes and paper looks, each
with seconds since the session opened, plus time spent in other windows
(``note_away``). Audio and photo bytes are never
kept. The progress report (progress_report.py) is built from this.

OpenAI Realtime sessions go through the same path: the adapter in
openai_realtime.py already yields Gemini-shaped dicts.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Callable

BOARD_CONTENT_CAP = 600


class TutorTranscript:
    def __init__(self, *, provider: str = "gemini", clock: Callable[[], float] = time.monotonic) -> None:
        self.provider = provider
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.ended_at: str | None = None
        self._clock = clock
        self._t0 = clock()
        self.entries: list[dict[str, Any]] = []
        self._duration: float | None = None

    def _elapsed(self) -> float:
        return round(self._clock() - self._t0, 1)

    def _speech(self, role: str, text: str) -> None:
        if not text:
            return
        last = self.entries[-1] if self.entries else None
        # Transcriptions stream in fragments; glue them onto the open turn.
        if last is not None and last["role"] == role and not last.get("closed"):
            last["text"] += text
            return
        self.entries.append({"t": self._elapsed(), "role": role, "text": text})

    def _close_turns(self) -> None:
        for entry in reversed(self.entries):
            if entry.get("closed"):
                break
            if entry["role"] in ("student", "tutor"):
                entry["closed"] = True

    def observe_server(self, payload: Any) -> None:
        if not isinstance(payload, dict):
            return
        sc = payload.get("serverContent") or {}
        if isinstance(sc, dict):
            student = (sc.get("inputTranscription") or {}).get("text")
            tutor = (sc.get("outputTranscription") or {}).get("text")
            if isinstance(student, str):
                self._speech("student", student)
            if isinstance(tutor, str):
                self._speech("tutor", tutor)
            if sc.get("turnComplete") or sc.get("interrupted"):
                self._close_turns()
        calls = (payload.get("toolCall") or {}).get("functionCalls") or []
        for call in calls:
            if not isinstance(call, dict):
                continue
            name = call.get("name")
            args = call.get("args") or {}
            self._close_turns()
            if name == "showOnBoard":
                self.entries.append({
                    "t": self._elapsed(),
                    "role": "board",
                    "kind": str(args.get("kind") or "text"),
                    "content": str(args.get("content") or "")[:BOARD_CONTENT_CAP],
                    "caption": str(args.get("caption") or ""),
                })
            elif name == "clearBoard":
                self.entries.append({"t": self._elapsed(), "role": "board", "kind": "clear"})
            elif name == "lookAtPaper":
                self.entries.append({"t": self._elapsed(), "role": "paper"})

    def note_away(self, seconds: int) -> None:
        """The student left the tutor window for ``seconds`` (logged on return)."""
        if seconds > 0:
            self._close_turns()
            self.entries.append({"t": self._elapsed(), "role": "away", "seconds": int(seconds)})

    def finish(self) -> None:
        if self.ended_at is None:
            self.ended_at = datetime.now(timezone.utc).isoformat()
            self._duration = self._elapsed()
            self._close_turns()

    @property
    def duration(self) -> float:
        return self._duration if self._duration is not None else self._elapsed()

    def turns(self) -> list[dict[str, Any]]:
        return [{k: v for k, v in e.items() if k != "closed"} for e in self.entries]

    def stats(self) -> dict[str, Any]:
        def count(role: str) -> int:
            return sum(1 for e in self.entries if e["role"] == role)

        return {
            "duration_sec": self.duration,
            "student_turns": count("student"),
            "tutor_turns": count("tutor"),
            "board_writes": sum(1 for e in self.entries if e["role"] == "board" and e.get("kind") != "clear"),
            "paper_looks": count("paper"),
            "student_words": sum(len(e["text"].split()) for e in self.entries if e["role"] == "student"),
            "away_count": count("away"),
            "away_sec": sum(e["seconds"] for e in self.entries if e["role"] == "away"),
        }

    def has_student_activity(self) -> bool:
        return any(e["role"] == "student" and e["text"].strip() for e in self.entries)

    def as_text(self) -> str:
        """Readable script for the report model."""
        lines = []
        for e in self.entries:
            stamp = f"[{int(e['t'] // 60):02d}:{int(e['t'] % 60):02d}]"
            role = e["role"]
            if role in ("student", "tutor"):
                lines.append(f"{stamp} {role.upper()}: {e['text'].strip()}")
            elif role == "paper":
                lines.append(f"{stamp} (tutor looked at the student's paper)")
            elif role == "away":
                lines.append(f"{stamp} (student came back after {e['seconds']} s in another window or tab)")
            elif e.get("kind") == "clear":
                lines.append(f"{stamp} (board cleared)")
            else:
                caption = f" — {e['caption']}" if e.get("caption") else ""
                lines.append(f"{stamp} BOARD [{e['kind']}]: {e['content']}{caption}")
        return "\n".join(lines)
