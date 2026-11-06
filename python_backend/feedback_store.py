"""Feedback the student (or a parent testing) sends from the board.

The faint pencil button on the board and on the "Your page" pane
(frontend/feedback.js) posts a short note, pictures of that pane and what
the app knew at that moment to ``POST /api/feedback``. Each one is kept in
``<FEEDBACK_DIR>/<id>/`` (default ``data/feedback``, git-ignored):

* ``feedback.json``: the note, which pane, the browser's context (session
  and capture id, course chip, board contents, last transcript turns, tool
  lines, latest page reading, page finding and turn, prepared animation,
  recent events), plus the server's models, and the image file names.
* ``screenshot.jpg``: the pane as drawn on screen.
* page pane only: ``pane.jpg`` (straightened page as shown), ``camera.jpg``
  (plain camera view) and ``tutor-photo.jpg`` (last photo the tutor got),
  when there were any.

Meant as labelled examples for later training and prompt tuning, next to
the Debug captures in data/captures/ (``captureId`` links the two).
"""
from __future__ import annotations

import base64
import binascii
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = "mytutor.feedback/v1"
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_IMAGES = 6
MAX_RECORD_BYTES = 512 * 1024
_ID_RE = re.compile(r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}$")
# Image names the browser sends, and the files they become.
IMAGE_FILES = {
    "screenshot": "screenshot.jpg",
    "pane": "pane.jpg",
    "camera": "camera.jpg",
    "tutorPhoto": "tutor-photo.jpg",
}


def feedback_dir() -> Path:
    return Path(os.environ.get("FEEDBACK_DIR") or "data/feedback")


def is_valid_feedback_id(feedback_id: str) -> bool:
    return bool(_ID_RE.match(feedback_id or ""))


def new_feedback_id(now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    return f"{now.strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"


def _decode_jpeg(data: Any) -> bytes | None:
    if not isinstance(data, str) or not data:
        return None
    if data.startswith("data:"):
        data = data.split(",", 1)[-1]
    try:
        raw = base64.b64decode(data, validate=False)
    except (binascii.Error, ValueError):
        return None
    if len(raw) > MAX_IMAGE_BYTES or not raw.startswith(b"\xff\xd8"):
        return None
    return raw


def save_feedback(
    record: dict,
    images: dict | None = None,
    *,
    server: dict | None = None,
    directory: str | os.PathLike[str] | None = None,
    now: datetime | None = None,
) -> dict:
    """Write one feedback item; returns the saved record (with ``id``)."""
    if not isinstance(record, dict):
        raise ValueError("record must be an object")
    if len(json.dumps(record, default=str)) > MAX_RECORD_BYTES:
        raise ValueError("record too large")
    now = now or datetime.now(timezone.utc)
    feedback_id = new_feedback_id(now)
    root = Path(directory) if directory is not None else feedback_dir()
    out = root / feedback_id
    out.mkdir(parents=True, exist_ok=False)

    saved: dict[str, str] = {}
    skipped: list[str] = []
    for name, data in list((images or {}).items())[:MAX_IMAGES]:
        filename = IMAGE_FILES.get(name)
        raw = _decode_jpeg(data)
        if filename is None or raw is None:
            skipped.append(str(name)[:40])
            continue
        (out / filename).write_bytes(raw)
        saved[name] = filename

    doc = {
        **record,
        "schema": SCHEMA,
        "id": feedback_id,
        "savedAt": now.isoformat(),
        "images": saved,
        **({"imagesSkipped": skipped} if skipped else {}),
        **({"server": server} if server else {}),
    }
    (out / "feedback.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False, default=str))
    return doc


def list_feedback(directory: str | os.PathLike[str] | None = None) -> list[dict]:
    """Newest first: id, pane, note, course and the image files."""
    root = Path(directory) if directory is not None else feedback_dir()
    if not root.is_dir():
        return []
    items: list[dict] = []
    for sub in sorted(root.iterdir(), reverse=True):
        if not is_valid_feedback_id(sub.name):
            continue
        try:
            doc = json.loads((sub / "feedback.json").read_text())
        except (OSError, ValueError):
            continue
        items.append(
            {
                "id": sub.name,
                "pane": doc.get("pane"),
                "note": doc.get("note"),
                "course": doc.get("course"),
                "captureId": doc.get("captureId"),
                "images": doc.get("images", {}),
            }
        )
    return items


def feedback_file(feedback_id: str, name: str, directory: str | os.PathLike[str] | None = None) -> Path | None:
    """A file of one feedback item (feedback.json or one of its images)."""
    allowed = {"feedback.json", *IMAGE_FILES.values()}
    if not is_valid_feedback_id(feedback_id) or name not in allowed:
        return None
    root = Path(directory) if directory is not None else feedback_dir()
    path = root / feedback_id / name
    return path if path.is_file() else None
