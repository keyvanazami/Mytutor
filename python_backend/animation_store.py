"""Keeps every animation the tutor draws, with what it was made for, so
later sessions can play it again instead of writing and rendering a new one.

animations.py already caches each render as ``ANIMATION_DIR/<key>.mp4``
(plus the scene code as ``<key>.py``), but only an identical request
(same concept, plan and avoid text) found it again, and the record of
which homework problem it belonged to lived in memory until the server
stopped. This module adds a ``<key>.json`` beside each video:

  {"key", "concept", "plan", "avoid", "source": "live"|"prebuild",
   "problem", "problem_fingerprint", "course", "unit", "nearest_library",
   "session_id", "model", "generator_version", "latex", "quality",
   "attempts", "render_seconds", "duration_seconds", "video_bytes",
   "created_at", "uses", "last_used_at"}

and makes the saved clips searchable the same way as the hand-written
library (animation_library.py): ``as_library`` turns them into library
entries, so the studio's word shortlist + Gemini pick also finds "a
saved animation about completing the square" for a differently worded
request. The 'avoid' rule still holds: a saved clip whose scene text
shows the new student's numbers is skipped.

Everything here is best effort; a missing or broken JSON file never
stops a session. Knobs (env): ANIMATION_REUSE=0 keeps saving metadata
but stops reusing saved clips for other wordings (an identical request
still plays the cached video), ANIMATION_DIR moves the folder.
"""
from __future__ import annotations

import ast
import json
import logging
import os
import shutil
import subprocess
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .animation_library import AnimationLibrary, LibraryEntry

log = logging.getLogger(__name__)

REUSE_ENABLED = os.environ.get("ANIMATION_REUSE", "1").strip().lower() not in ("0", "off", "false", "no")
SAVED_ID_PREFIX = "saved-"
FFPROBE_TIMEOUT = 10


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class SavedAnimation:
    """What one saved clip was made for and how."""

    key: str
    concept: str = ""
    plan: str = ""
    avoid: str = ""
    source: str = ""  # "live" (explainWithAnimation) or "prebuild"
    problem: str = ""  # the homework problem it was prepared for
    problem_fingerprint: str = ""  # animation_prebuild.fingerprint(problem)
    course: str = ""
    course_id: str = ""  # practice/curriculum id, e.g. "calc"
    unit: str = ""
    nearest_library: str = ""  # closest hand-written library id, as a topic guess
    session_id: str = ""
    model: str = ""
    generator_version: str = ""
    latex: bool = False
    quality: str = ""
    attempts: int = 0
    render_seconds: float = 0.0
    duration_seconds: float | None = None
    video_bytes: int = 0
    created_at: str = ""
    uses: int = 0  # times played again after it was made
    last_used_at: str = ""
    critic: dict = field(default_factory=dict)  # animation_critic verdict, {} if not reviewed
    revised: bool = False  # re-rendered once after a major critic issue

    @classmethod
    def from_dict(cls, data: dict) -> "SavedAnimation":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

    def to_dict(self) -> dict:
        return asdict(self)


def scene_texts(code: str) -> str:
    """The string literals in a scene (what it writes on screen), used to
    check a saved clip against a new student's numbers."""
    try:
        tree = ast.parse(code or "")
    except SyntaxError:
        return ""
    return " ".join(
        node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)
    )[:4000]


def video_duration(path: Path) -> float | None:
    """Length in seconds via ffprobe (manim needs ffmpeg, which ships it),
    or None when it can't be measured."""
    exe = shutil.which("ffprobe")
    if exe is None:
        return None
    try:
        out = subprocess.run(
            [exe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=FFPROBE_TIMEOUT, check=False,
        ).stdout.strip()
        return round(float(out), 2) if out else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


@dataclass(frozen=True)
class SavedEntry(LibraryEntry):
    """A saved clip as a library entry: same matching, but its video key
    is the clip's own cache key (not the "library:" hash)."""

    video_key: str = ""

    @property
    def key(self) -> str:  # type: ignore[override]
        return self.video_key


class AnimationStore:
    """The saved clips in one folder (ANIMATION_DIR)."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self._clips: dict[str, SavedAnimation] | None = None
        self._library: AnimationLibrary | None = None

    # -- files --

    def meta_path(self, key: str) -> Path:
        return self.root / f"{key}.json"

    def video_path(self, key: str) -> Path:
        return self.root / f"{key}.mp4"

    def code_path(self, key: str) -> Path:
        return self.root / f"{key}.py"

    def _load(self) -> dict[str, SavedAnimation]:
        if self._clips is None:
            clips: dict[str, SavedAnimation] = {}
            if self.root.is_dir():
                for path in sorted(self.root.glob("*.json")):
                    try:
                        clip = SavedAnimation.from_dict(json.loads(path.read_text(encoding="utf-8")))
                    except (OSError, ValueError, TypeError) as err:
                        log.warning("[animations] saved metadata %s unreadable: %s", path.name, err)
                        continue
                    if clip.key == path.stem and self.video_path(clip.key).is_file():
                        clips[clip.key] = clip
            self._clips = clips
        return self._clips

    def _write(self, clip: SavedAnimation) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        part = self.meta_path(clip.key).with_suffix(".json.part")
        part.write_text(json.dumps(clip.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        part.replace(self.meta_path(clip.key))

    # -- reading --

    def all(self) -> list[SavedAnimation]:
        """Every saved clip whose video exists, newest first."""
        return sorted(self._load().values(), key=lambda c: c.created_at, reverse=True)

    def get(self, key: str) -> SavedAnimation | None:
        return self._load().get(key)

    def by_fingerprint(self, fp: str) -> SavedAnimation | None:
        """The newest clip prepared for this homework problem."""
        if not fp:
            return None
        return next((c for c in self.all() if c.problem_fingerprint == fp), None)

    def prepared_map(self) -> dict[str, str]:
        """Problem fingerprint -> video key, for AnimationStudio.prepared."""
        out: dict[str, str] = {}
        for clip in reversed(self.all()):  # oldest first, so the newest wins
            if clip.problem_fingerprint:
                out[clip.problem_fingerprint] = clip.key
        return out

    def as_library(self) -> AnimationLibrary:
        """Saved clips as a searchable library rooted at this folder."""
        if self._library is None:
            entries = []
            for clip in self.all():
                if not clip.concept:
                    continue
                code = ""
                try:
                    code = self.code_path(clip.key).read_text(encoding="utf-8")
                except OSError:
                    pass
                entries.append(SavedEntry(
                    id=SAVED_ID_PREFIX + clip.key,
                    title=clip.concept[:120],
                    concept=clip.concept,
                    description=clip.plan,
                    example=scene_texts(code),
                    courses=(clip.course,) if clip.course else (),
                    course_ids=(clip.course_id,) if clip.course_id else (),
                    unit=clip.unit,
                    video=f"{clip.key}.mp4",
                    video_key=clip.key,
                ))
            self._library = AnimationLibrary(entries, self.root)
        return self._library

    # -- writing --

    def save(self, key: str, code: str, meta: dict[str, Any]) -> SavedAnimation | None:
        """Write the scene code and metadata for a fresh render."""
        try:
            self.root.mkdir(parents=True, exist_ok=True)
            self.code_path(key).write_text(code, encoding="utf-8")
            video = self.video_path(key)
            clip = SavedAnimation.from_dict({**meta, "key": key})
            clip.created_at = clip.created_at or _now()
            if video.is_file():
                clip.video_bytes = video.stat().st_size
                if clip.duration_seconds is None:
                    clip.duration_seconds = video_duration(video)
            self._write(clip)
        except OSError as err:
            log.warning("[animations] could not save metadata for %s: %s", key, err)
            return None
        self._load()[key] = clip
        self._library = None  # rebuilt with the new clip on next search
        return clip

    def record_use(self, key: str) -> None:
        """A saved clip played again (counts what is worth keeping)."""
        clip = self.get(key)
        if clip is None:
            return
        clip.uses += 1
        clip.last_used_at = _now()
        try:
            self._write(clip)
        except OSError:
            pass

    def add_problem(self, key: str, problem: str, fp: str) -> None:
        """Remember that a clip also serves this homework problem, when it
        had none yet (a live clip later prepared for a problem)."""
        clip = self.get(key)
        if clip is None or clip.problem_fingerprint or not fp:
            return
        clip.problem, clip.problem_fingerprint = problem[:400], fp
        try:
            self._write(clip)
        except OSError:
            pass
