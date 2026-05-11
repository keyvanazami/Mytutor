"""Persistence abstraction for lessons — Python mirror of
``backend/lesson-store.js``.

Decouples "save this lesson" from the disk format so the storage backend
can be swapped without touching the FastAPI routes. The runtime ``lessons``
OrderedDict in ``server.py`` remains the source of truth for the visual
endpoint; Save copies cache → store, Load copies store → cache.

Disk layout (under ``root_dir``)::

    <id>/manifest.json
    <id>/visuals/paragraph-<N>.js

All store methods are async to keep the interface uniform with the rest
of the FastAPI stack; the disk implementation offloads blocking I/O to
``asyncio.to_thread`` so the event loop isn't stalled.

To plug a different backend in: subclass ``LessonStore`` and either pass
the instance into ``create_lesson_store(impl=...)`` or extend the
factory's ``kind`` dispatch.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any, Mapping


VALID_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class LessonStore:
    """Abstract base. All methods are async."""

    async def save(self, lesson_id: str, lesson: Mapping[str, Any]) -> dict:
        raise NotImplementedError

    async def load(self, lesson_id: str) -> dict | None:
        raise NotImplementedError

    async def list(self) -> list[dict]:
        raise NotImplementedError

    async def delete(self, lesson_id: str) -> bool:
        raise NotImplementedError

    async def has(self, lesson_id: str) -> bool:
        raise NotImplementedError


class DiskLessonStore(LessonStore):
    """Disk-backed implementation. Wire-compatible with ``DiskLessonStore``
    in the JS backend — same manifest field names, same per-paragraph
    visual file naming."""

    def __init__(self, root_dir: str | os.PathLike[str]) -> None:
        self.root_dir = Path(root_dir).resolve()

    def _lesson_dir(self, lesson_id: str) -> Path:
        if not isinstance(lesson_id, str) or not VALID_ID.match(lesson_id):
            raise ValueError(f"invalid lesson id: {lesson_id!r}")
        return self.root_dir / lesson_id

    async def save(self, lesson_id: str, lesson: Mapping[str, Any]) -> dict:
        return await asyncio.to_thread(self._save_sync, lesson_id, lesson)

    def _save_sync(self, lesson_id: str, lesson: Mapping[str, Any]) -> dict:
        dir_ = self._lesson_dir(lesson_id)
        visuals_dir = dir_ / "visuals"
        visuals_dir.mkdir(parents=True, exist_ok=True)

        # `visuals` is a plain dict {idx: jsCode} in the Python in-memory cache.
        visuals: Mapping[int, str] = lesson.get("visuals") or {}
        # The kinds map may show up under either `visual_kinds` (Python in-
        # memory shape) or `visualKinds` (the camelCase wire shape).
        kinds_raw = lesson.get("visual_kinds")
        if kinds_raw is None:
            kinds_raw = lesson.get("visualKinds") or {}

        visual_kinds: dict[str, str] = {}
        for idx_key, code in visuals.items():
            try:
                idx = int(idx_key)
            except (TypeError, ValueError):
                continue
            if idx < 0:
                continue
            # kinds_raw can be keyed by int or by str — handle both.
            kind = (
                kinds_raw.get(idx)
                if isinstance(kinds_raw, dict) and idx in kinds_raw
                else kinds_raw.get(str(idx)) if isinstance(kinds_raw, dict) else None
            )
            visual_kinds[str(idx)] = kind or "js"
            (visuals_dir / f"paragraph-{idx}.js").write_text(
                str(code or ""), encoding="utf-8"
            )

        paragraphs = lesson.get("paragraphs") or []
        quiz = lesson.get("quiz")
        manifest = {
            "id": lesson_id,
            "topic": lesson.get("topic"),
            "paragraphs": paragraphs,
            "sources": lesson.get("sources"),
            "sourceIds": lesson.get("sourceIds") or lesson.get("source_ids"),
            "level": lesson.get("level"),
            "visualKinds": visual_kinds,
            "quiz": quiz if isinstance(quiz, list) else None,
            "createdAt": int(
                lesson.get("createdAt") or lesson.get("created_at") or (time.time() * 1000)
            ),
            "savedAt": int(time.time() * 1000),
            "paragraphCount": len(paragraphs) if isinstance(paragraphs, list) else 0,
        }
        (dir_ / "manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )
        return manifest

    async def load(self, lesson_id: str) -> dict | None:
        return await asyncio.to_thread(self._load_sync, lesson_id)

    def _load_sync(self, lesson_id: str) -> dict | None:
        dir_ = self._lesson_dir(lesson_id)
        manifest_path = dir_ / "manifest.json"
        if not manifest_path.exists():
            return None
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

        visuals: dict[int, str] = {}
        visual_kinds: dict[int, str] = {}
        for k, kind in (manifest.get("visualKinds") or {}).items():
            try:
                idx = int(k)
            except (TypeError, ValueError):
                continue
            if idx < 0:
                continue
            visuals[idx] = (dir_ / "visuals" / f"paragraph-{idx}.js").read_text(
                encoding="utf-8"
            )
            visual_kinds[idx] = kind
        return {
            "id": lesson_id,
            "topic": manifest.get("topic"),
            "paragraphs": manifest.get("paragraphs"),
            "sources": manifest.get("sources"),
            "sourceIds": manifest.get("sourceIds"),
            "level": manifest.get("level"),
            "visuals": visuals,
            "visual_kinds": visual_kinds,
            "quiz": manifest.get("quiz") if isinstance(manifest.get("quiz"), list) else None,
            "createdAt": manifest.get("createdAt"),
            "savedAt": manifest.get("savedAt"),
        }

    async def has(self, lesson_id: str) -> bool:
        return await asyncio.to_thread(
            lambda: (self._lesson_dir(lesson_id) / "manifest.json").exists()
        )

    async def list(self) -> list[dict]:
        return await asyncio.to_thread(self._list_sync)

    def _list_sync(self) -> list[dict]:
        if not self.root_dir.exists():
            return []
        out: list[dict] = []
        for entry in self.root_dir.iterdir():
            if not entry.is_dir():
                continue
            if not VALID_ID.match(entry.name):
                continue
            manifest_path = entry / "manifest.json"
            if not manifest_path.exists():
                continue
            try:
                m = json.loads(manifest_path.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001 — skip unreadable manifests
                continue
            paragraphs = m.get("paragraphs") or []
            out.append(
                {
                    "id": m.get("id") or entry.name,
                    "topic": m.get("topic"),
                    "level": m.get("level"),
                    "sourceIds": m.get("sourceIds"),
                    "paragraphCount": m.get(
                        "paragraphCount",
                        len(paragraphs) if isinstance(paragraphs, list) else 0,
                    ),
                    "createdAt": m.get("createdAt"),
                    "savedAt": m.get("savedAt"),
                }
            )
        out.sort(key=lambda x: x.get("savedAt") or 0, reverse=True)
        return out

    async def delete(self, lesson_id: str) -> bool:
        return await asyncio.to_thread(self._delete_sync, lesson_id)

    def _delete_sync(self, lesson_id: str) -> bool:
        dir_ = self._lesson_dir(lesson_id)
        if not (dir_ / "manifest.json").exists():
            return False
        shutil.rmtree(dir_, ignore_errors=True)
        return True


def create_lesson_store(
    kind: str | None = None,
    root_dir: str | os.PathLike[str] | None = None,
    impl: LessonStore | None = None,
) -> LessonStore:
    """Factory. Configurable via env (LESSON_STORE, LESSON_STORE_DIR) or
    direct args. Pass ``impl`` to inject a custom implementation."""
    if impl is not None:
        if not isinstance(impl, LessonStore):
            raise TypeError("impl must subclass LessonStore")
        return impl
    kind = kind or os.environ.get("LESSON_STORE") or "disk"
    if kind == "disk":
        root = (
            root_dir
            or os.environ.get("LESSON_STORE_DIR")
            or os.path.join(os.getcwd(), "saved-lessons")
        )
        return DiskLessonStore(root_dir=root)
    raise ValueError(f"unknown LESSON_STORE kind: {kind!r}")
