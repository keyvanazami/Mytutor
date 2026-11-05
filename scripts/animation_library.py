#!/usr/bin/env python3
"""Build the index of the prebuilt animation library and render its videos.

  python scripts/animation_library.py index            # index.json + CURRICULUM.md from the scenes
  python scripts/animation_library.py status           # which videos exist
  python scripts/animation_library.py render           # render every missing video
  python scripts/animation_library.py render chain-rule riemann-sums --force
  python scripts/animation_library.py render --quality h --jobs 3

Each scene file in animation_library/scenes/<unit>/<id>.py carries a META
dict (id, title, courses, unit, CED topics, concept, description, tags,
aliases, example). ``index`` reads those without importing manim, so it
runs anywhere; ``render`` needs manim (see README "Math animations") and
writes animation_library/videos/<id>.mp4, which git ignores.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = Path(os.environ.get("ANIMATION_LIBRARY_DIR") or ROOT / "animation_library")
SCENES = LIB / "scenes"
REQUIRED = ("id", "title", "courses", "unit", "concept", "description", "tags")
# (course name in META "courses", course id shared with curriculum/<id>.json)
COURSES = (
    ("AP Precalculus", "precalc"),
    ("AP Calculus AB", "calc"),
    ("AP Calculus BC", "calc"),
    ("AP Statistics", "stats"),
    ("AP Physics 1", "physics-1"),
    ("AP Physics 2", "physics-2"),
    ("AP Physics C: Mechanics", "physics-c-mech"),
    ("AP Physics C: Electricity and Magnetism", "physics-c-em"),
    ("AP Chemistry", "chemistry"),
    ("AP Biology", "biology"),
    ("AP Environmental Science", "environmental-science"),
    ("AP Computer Science A", "computer-science-a"),
    ("AP Computer Science Principles", "computer-science-principles"),
    ("AP Macroeconomics", "macroeconomics"),
    ("AP Microeconomics", "microeconomics"),
    ("AP Psychology", "psychology"),
    ("AP Human Geography", "human-geography"),
    ("AP United States Government and Politics", "us-government"),
    ("AP Music Theory", "music-theory"),
)
COURSE_ORDER = tuple(name for name, _ in COURSES)
COURSE_IDS = dict(COURSES)
# Unit-name prefixes ("Calc 2: ..."), in the order CURRICULUM.md lists them.
# Mech = AP Physics 1 units 1-8 and AP Physics C: Mechanics units 1-7 (same
# CED titles); Phys = AP Physics 2 (units 9-15); EM = Physics C: E&M (8-13).
UNIT_ORDER = ("Precalc", "Calc", "Stats", "Mech", "Phys", "EM", "Chem", "Bio", "EnvSci",
              "CSA", "CSP", "Micro", "Macro", "Psych", "HuGeo", "Gov", "Music")


def read_scene(path: Path) -> dict:
    """META plus the scene class name, read with ast (no manim import)."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    meta = None
    classes = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "META" for t in node.targets):
            meta = ast.literal_eval(node.value)
        elif isinstance(node, ast.ClassDef):
            classes.append(node.name)
    if meta is None:
        raise ValueError(f"{path}: no META dict")
    missing = [k for k in REQUIRED if not meta.get(k)]
    if missing:
        raise ValueError(f"{path}: META is missing {', '.join(missing)}")
    if meta["id"] != path.stem:
        raise ValueError(f"{path}: META id {meta['id']!r} must match the file name")
    if len(classes) != 1:
        raise ValueError(f"{path}: expected exactly one scene class, found {classes}")
    unknown = [c for c in meta["courses"] if c not in COURSE_IDS]
    if unknown:
        raise ValueError(f"{path}: unknown course(s) {unknown}; add them to COURSES")
    prefix = str(meta["unit"]).split(" ")[0]
    if prefix not in UNIT_ORDER:
        raise ValueError(f"{path}: unit {meta['unit']!r} must start with one of {', '.join(UNIT_ORDER)}")
    return {
        **meta,
        "course_ids": sorted({COURSE_IDS[c] for c in meta["courses"]}, key=list(COURSE_IDS.values()).index),
        "scene_file": path.relative_to(LIB).as_posix(),
        "scene_class": classes[0],
        "video": f"videos/{meta['id']}.mp4",
    }


def scene_files() -> list[Path]:
    return sorted(p for p in SCENES.glob("*/*.py") if p.name != "style.py")


def build_index() -> dict:
    entries = [read_scene(p) for p in scene_files()]
    ids = [e["id"] for e in entries]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"duplicate ids: {sorted(dupes)}")
    return {
        "about": (
            "Prebuilt Manim animations for AP courses (math, sciences, computer science, economics, "
            "psychology, human geography, government, music theory), by College Board CED unit and topic. "
            "Generated from the META dicts in scenes/ by scripts/animation_library.py index; "
            "edit the scene files, not this file. Videos are rendered locally into videos/."
        ),
        "version": 1,
        "animations": entries,
    }


def curriculum_markdown(index: dict) -> str:
    out = [
        "# Animation library: curriculum list",
        "",
        "Generated by `python scripts/animation_library.py index` from the scene files; do not edit by hand.",
        "Topic numbers follow the College Board course and exam descriptions (\"P\" = AP Precalculus).",
        "Mech units are AP Physics 1 units 1-8 and AP Physics C: Mechanics units 1-7 (same CED titles);",
        "Phys units are AP Physics 2 (units 9-15); EM units are AP Physics C: Electricity and Magnetism (units 8-13).",
        "",
    ]
    units: dict[str, list[dict]] = {}
    for e in index["animations"]:
        units.setdefault(e["unit"], []).append(e)

    def unit_key(name: str) -> tuple:
        prefix = name.split(" ")[0]
        course = UNIT_ORDER.index(prefix) if prefix in UNIT_ORDER else len(UNIT_ORDER)
        num = int("".join(ch for ch in name.split(":")[0] if ch.isdigit()) or 0)
        return (course, num)

    for unit in sorted(units, key=unit_key):
        out += [f"## {unit}", "", "| Animation | Courses | CED topics | What it shows |", "|---|---|---|---|"]
        def topic_key(e: dict) -> tuple:
            first = (e.get("ced_topics") or ["0.0"])[0].replace("P ", "")
            return tuple(int(x) for x in first.split(".") if x.isdigit())

        for e in sorted(units[unit], key=topic_key):
            courses = ", ".join(c.replace("AP ", "") for c in sorted(e["courses"], key=COURSE_ORDER.index))
            topics = ", ".join(e.get("ced_topics", []))
            desc = e["description"].replace("|", "\\|")
            out.append(f"| **{e['title']}** (`{e['id']}`) | {courses} | {topics} | {desc} |")
        out.append("")
    out.append(f"{len(index['animations'])} animations.")
    return "\n".join(out) + "\n"


def write_index() -> dict:
    index = build_index()
    (LIB / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (LIB / "CURRICULUM.md").write_text(curriculum_markdown(index), encoding="utf-8")
    return index


def manim_cmd() -> list[str] | None:
    custom = os.environ.get("MANIM_CMD", "").strip()
    if custom:
        return shlex.split(custom)
    if shutil.which("manim"):
        return [shutil.which("manim")]
    try:
        import importlib.util

        if importlib.util.find_spec("manim") is not None:
            return [sys.executable, "-m", "manim"]
    except Exception:  # noqa: BLE001
        pass
    return None


def render_one(cmd: list[str], entry: dict, quality: str) -> tuple[str, bool, str]:
    out = LIB / entry["video"]
    with tempfile.TemporaryDirectory(prefix="mytutor-lib-") as tmp:
        args = [*cmd, "render", f"-q{quality}", "--format", "mp4", "--disable_caching",
                "--progress_bar", "none", "-v", "WARNING", "--media_dir", tmp, "-o", entry["id"],
                str(LIB / entry["scene_file"]), entry["scene_class"]]
        proc = subprocess.run(args, capture_output=True, text=True)
        videos = [p for p in Path(tmp).rglob(f"{entry['id']}.mp4") if "partial_movie_files" not in p.parts]
        if proc.returncode != 0 or not videos:
            tail = "\n".join((proc.stdout + proc.stderr).strip().splitlines()[-12:])
            return entry["id"], False, tail
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(videos[0], out)
    return entry["id"], True, f"{out.stat().st_size / 1e6:.1f} MB"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("index", help="rebuild index.json and CURRICULUM.md")
    sub.add_parser("status", help="list rendered and missing videos")
    r = sub.add_parser("render", help="render videos (missing ones unless --force)")
    r.add_argument("ids", nargs="*", help="only these animation ids")
    r.add_argument("--quality", "-q", default=os.environ.get("ANIMATION_QUALITY", "m"), choices=["l", "m", "h"])
    r.add_argument("--force", action="store_true", help="re-render videos that already exist")
    r.add_argument("--jobs", "-j", type=int, default=2, help="renders at once (default 2)")
    args = ap.parse_args()

    index = write_index()
    entries = index["animations"]
    if args.cmd == "index":
        print(f"index.json + CURRICULUM.md: {len(entries)} animations")
        return 0
    if args.cmd == "status":
        done = [e for e in entries if (LIB / e["video"]).is_file()]
        for e in entries:
            print(("✓ " if e in done else "· ") + e["id"])
        print(f"{len(done)} of {len(entries)} rendered")
        return 0

    known = {e["id"] for e in entries}
    unknown = [i for i in args.ids if i not in known]
    if unknown:
        print("unknown ids: " + ", ".join(unknown), file=sys.stderr)
        return 2
    todo = [e for e in entries if (not args.ids or e["id"] in args.ids)]
    if not args.force:
        todo = [e for e in todo if not (LIB / e["video"]).is_file()]
    if not todo:
        print("nothing to render (use --force to redo)")
        return 0
    cmd = manim_cmd()
    if cmd is None:
        print("manim is not installed; see README 'Math animations'", file=sys.stderr)
        return 1
    print(f"rendering {len(todo)} animation(s) at -q{args.quality} with {args.jobs} job(s)…")
    failed = 0
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        for i, (aid, ok, info) in enumerate(pool.map(lambda e: render_one(cmd, e, args.quality), todo), 1):
            print(f"[{i}/{len(todo)}] {'ok  ' if ok else 'FAIL'} {aid}  {info if ok else ''}")
            if not ok:
                failed += 1
                print("    " + info.replace("\n", "\n    "))
    print(f"done: {len(todo) - failed} rendered, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
