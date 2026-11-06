"""Learner profiles and each learner's practice history.

Layout (under ``LEARNERS_DIR``, default ``data/learners``, git-ignored)::

    index.json           {"learners": [ids in picker order], "default": id}
    <id>/profile.json    {"id", "name", "created_at", "avatar", "voices", "recent_courses"}
    <id>/history.jsonl   one event per line, only ever appended to

History events (``kind``):

    served    a practice problem went on the board
              {problem, unit, course, skills, level, text?}
    result    how it went, from the tutor's recordPracticeResult (or
              "skipped" when the next problem came first)
              {problem, unit, course, skills, level, outcome, hints, weight}
    homework  a problem from a homework session's parent report
              {skills, outcome, hints, weight}

Mastery (mastery.py) is computed from the history whenever it is needed,
so changing the tracing maths never needs a data migration. The board
picks a learner (frontend/learner-menu.js) and sends ``?learner=<id>`` on
/ws; adding, renaming, deleting and resetting go through the parent page
(PIN). See docs/LEARNERS.md.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import shutil
import threading
import time
from pathlib import Path
from typing import Any

from .settings import env_str

LEARNERS_DIR = env_str("LEARNERS_DIR", "data/learners")

VALID_ID = re.compile(r"^[0-9a-f]{8}$")
MAX_NAME = 40
MAX_LEARNERS = 12
RECENT_COURSES = 3
# Fields the board may change without the parent PIN.
PREF_FIELDS = ("avatar", "voices", "recent_courses")


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def clean_name(name: Any) -> str:
    text = re.sub(r"\s+", " ", str(name or "")).strip()[:MAX_NAME]
    if not text:
        raise ValueError("A learner needs a name.")
    return text


def own_problem_id(text: str) -> str:
    """Id for a problem the tutor wrote: a hash of its words, so the same
    problem written twice gets the same id."""
    norm = re.sub(r"\s+", " ", str(text or "").strip().lower())
    return "own:" + hashlib.sha256(norm.encode("utf-8")).hexdigest()[:12]


class LearnerStore:
    def __init__(self, root_dir: str | Path | None = None) -> None:
        self.root = Path(root_dir or LEARNERS_DIR)
        self._lock = threading.RLock()

    # ---- files ----

    def _index_path(self) -> Path:
        return self.root / "index.json"

    def _dir(self, learner_id: str) -> Path:
        if not VALID_ID.match(str(learner_id or "")):
            raise KeyError(learner_id)
        return self.root / learner_id

    @staticmethod
    def _write_json(path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    def _read_index(self) -> dict[str, Any]:
        try:
            data = json.loads(self._index_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        ids = [i for i in data.get("learners") or [] if VALID_ID.match(str(i)) and (self.root / i).is_dir()]
        default = data.get("default") if data.get("default") in ids else (ids[0] if ids else None)
        return {"learners": ids, "default": default}

    # ---- profiles ----

    def list(self) -> list[dict[str, Any]]:
        with self._lock:
            index = self._read_index()
            out = []
            for lid in index["learners"]:
                p = self.get(lid)
                if p is not None:
                    out.append({**p, "default": lid == index["default"]})
            return out

    def get(self, learner_id: Any) -> dict[str, Any] | None:
        try:
            path = self._dir(str(learner_id)) / "profile.json"
            return json.loads(path.read_text(encoding="utf-8"))
        except (KeyError, OSError, ValueError):
            return None

    def default_id(self) -> str | None:
        with self._lock:
            return self._read_index()["default"]

    def resolve(self, learner_id: Any) -> dict[str, Any] | None:
        """The learner a session is for: the one asked for, else the default."""
        return self.get(learner_id) or (self.get(self.default_id()) if self.default_id() else None)

    def create(self, name: Any, *, avatar: str | None = None) -> dict[str, Any]:
        with self._lock:
            index = self._read_index()
            if len(index["learners"]) >= MAX_LEARNERS:
                raise ValueError(f"At most {MAX_LEARNERS} learners.")
            lid = secrets.token_hex(4)
            while (self.root / lid).exists():
                lid = secrets.token_hex(4)
            profile = {
                "id": lid,
                "name": clean_name(name),
                "created_at": now_iso(),
                "avatar": avatar or None,
                "voices": {},
                "recent_courses": [],
            }
            self._write_json(self._dir(lid) / "profile.json", profile)
            ids = index["learners"] + [lid]
            self._write_json(self._index_path(), {"learners": ids, "default": index["default"] or lid})
            return profile

    def update(self, learner_id: str, **fields: Any) -> dict[str, Any]:
        with self._lock:
            profile = self.get(learner_id)
            if profile is None:
                raise KeyError(learner_id)
            if "name" in fields and fields["name"] is not None:
                profile["name"] = clean_name(fields["name"])
            if "avatar" in fields:
                profile["avatar"] = str(fields["avatar"])[:40] if fields["avatar"] else None
            if isinstance(fields.get("voices"), dict):
                profile["voices"] = {str(k)[:20]: str(v)[:40] for k, v in fields["voices"].items() if v}
            if isinstance(fields.get("recent_courses"), list):
                profile["recent_courses"] = [str(c)[:40] for c in fields["recent_courses"]][:RECENT_COURSES]
            self._write_json(self._dir(learner_id) / "profile.json", profile)
            if fields.get("default"):
                index = self._read_index()
                self._write_json(self._index_path(), {**index, "default": learner_id})
            return profile

    def delete(self, learner_id: str) -> bool:
        with self._lock:
            index = self._read_index()
            if learner_id not in index["learners"]:
                return False
            shutil.rmtree(self._dir(learner_id), ignore_errors=True)
            ids = [i for i in index["learners"] if i != learner_id]
            default = index["default"] if index["default"] != learner_id else (ids[0] if ids else None)
            self._write_json(self._index_path(), {"learners": ids, "default": default})
            return True

    def reset(self, learner_id: str) -> bool:
        """Forget the history (problems done, mastery), keep the profile."""
        with self._lock:
            if self.get(learner_id) is None:
                return False
            path = self._dir(learner_id) / "history.jsonl"
            if path.exists():
                path.unlink()
            return True

    def ensure_default(self, name: str = "") -> dict[str, Any]:
        """First start: one learner, named after the parent page's student
        name (or "Student"), so existing set-ups keep working."""
        with self._lock:
            existing = self.list()
            if existing:
                return next((p for p in existing if p["default"]), existing[0])
            return self.create(name.strip() or "Student")

    # ---- history ----

    def append(self, learner_id: str, event: dict[str, Any]) -> dict[str, Any]:
        line = {"t": now_iso(), **event}
        with self._lock:
            path = self._dir(learner_id) / "history.jsonl"
            path.parent.mkdir(parents=True, exist_ok=True)
            # Start on a fresh line if a crash left half of one.
            lead = ""
            if path.exists() and path.stat().st_size:
                with path.open("rb") as fh:
                    fh.seek(-1, 2)
                    lead = "" if fh.read(1) == b"\n" else "\n"
            with path.open("a", encoding="utf-8") as fh:
                fh.write(lead + json.dumps(line, ensure_ascii=False) + "\n")
        return line

    def history(self, learner_id: str) -> list[dict[str, Any]]:
        try:
            path = self._dir(learner_id) / "history.jsonl"
            text = path.read_text(encoding="utf-8")
        except (KeyError, OSError):
            return []
        out = []
        for raw in text.splitlines():
            try:
                event = json.loads(raw)
            except ValueError:
                continue  # a half-written line after a crash
            if isinstance(event, dict):
                out.append(event)
        return out


class LearnerHistory:
    """One learner's history as practice.PracticeSession sees it: what
    they have done before, and a way to add to it."""

    def __init__(self, store: LearnerStore, learner_id: str, session_id: str = "") -> None:
        self.store = store
        self.learner_id = learner_id
        self.session_id = session_id
        self.events = store.history(learner_id)

    @property
    def profile(self) -> dict[str, Any] | None:
        return self.store.get(self.learner_id)

    def seen_problem_ids(self) -> set[str]:
        return {str(e.get("problem")) for e in self.events if e.get("kind") == "served" and e.get("problem")}

    def own_problems(self, unit: str, limit: int = 5) -> list[str]:
        texts = [str(e.get("text")) for e in self.events
                 if e.get("kind") == "served" and e.get("unit") == unit and e.get("text")]
        return texts[-limit:]

    def last_course(self) -> str | None:
        for e in reversed(self.events):
            if e.get("course"):
                return str(e["course"])
        return None

    def record(self, event: dict[str, Any]) -> dict[str, Any]:
        if self.session_id:
            event = {**event, "session": self.session_id}
        line = self.store.append(self.learner_id, event)
        self.events.append(line)
        return line
