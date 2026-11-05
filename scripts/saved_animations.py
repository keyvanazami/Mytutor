#!/usr/bin/env python3
"""List the animations the tutor drew and kept (python_backend/animation_store.py).

  python scripts/saved_animations.py            # newest first, one line each
  python scripts/saved_animations.py --json     # the full metadata records
  python scripts/saved_animations.py <key>      # one record + its scene code path

Clips live in ANIMATION_DIR (default data/animations/, git-ignored) as
<key>.mp4 + <key>.py + <key>.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from python_backend.animation_store import AnimationStore  # noqa: E402
from python_backend.animations import ANIMATION_DIR  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("key", nargs="?", help="show one clip")
    ap.add_argument("--json", action="store_true", help="print full records as JSON")
    ap.add_argument("--dir", type=Path, default=ANIMATION_DIR, help="folder (default ANIMATION_DIR)")
    args = ap.parse_args(argv)
    store = AnimationStore(args.dir)
    if args.key:
        clip = store.get(args.key)
        if clip is None:
            print(f"no saved animation {args.key} in {args.dir}", file=sys.stderr)
            return 1
        print(json.dumps(clip.to_dict(), indent=2, ensure_ascii=False))
        print(f"video: {store.video_path(clip.key)}\nscene: {store.code_path(clip.key)}")
        return 0
    clips = store.all()
    if args.json:
        print(json.dumps([c.to_dict() for c in clips], indent=2, ensure_ascii=False))
        return 0
    print(f"{len(clips)} saved animations in {args.dir}")
    for c in clips:
        where = c.unit or c.nearest_library or "-"
        dur = f"{c.duration_seconds:.0f}s" if c.duration_seconds else "?s"
        print(f"{c.key}  {c.created_at[:10]}  {c.source or '?':8} {dur:>4}  used {c.uses:<3} {where:28.28}  {c.concept[:60]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
