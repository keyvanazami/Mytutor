#!/usr/bin/env python3
"""Refresh curriculum/<course>.json from the College Board Course and
Exam Description (CED) PDFs.

    python scripts/fetch_curriculum.py              # every course, write changes
    python scripts/fetch_curriculum.py calc stats   # just these
    python scripts/fetch_curriculum.py --check      # report only, write nothing
    python scripts/fetch_curriculum.py --pdf calc=~/Downloads/calc-ced.pdf

Each course file names its CED in sources.ced_pdf. The script downloads
it (cached in data/curriculum-cache/), pulls the text out with pypdf
(pip install pypdf; only this script needs it), finds the "UNIT n" and
"TOPIC n.m" headings and their titles, and updates the course file:
changed titles are replaced, titles it saw are no longer marked
"unverified", new topics are added, and anything it could not find is
reported and left as it was. Our own fields (aliases, assumes, bc_only,
legacy_units) are kept. Only the structure is stored, not CED prose.

When College Board publishes a new CED edition at a new address, put
the new URL in sources.ced_pdf (and ced) and run this again. See
docs/CURRICULUM_GROUNDING.md.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CURRICULUM = ROOT / "curriculum"
CACHE = ROOT / "data" / "curriculum-cache"
USER_AGENT = "MyTutor curriculum fetcher (personal homework tutor)"

_STOP_PREFIXES = (
    "required course content", "suggested skill", "enduring understanding",
    "learning objective", "essential knowledge", "available resources",
    "exclusion statement", "illustrative example", "ap exam", "unit at a glance",
    "big idea", "skill", "topic ", "unit ", "class periods", "return to table",
    "©", "course framework", "ap ",
)
_JOINERS = ("and", "or", "of", "the", "for", "to", "in", "with", "a", "an", "on", "by", "between", "using")

TOPIC_RE = re.compile(r"^TOPIC\s+(\d{1,2}\.\d{1,2})\b[\s:.\-–—]*(.*)$", re.I)
UNIT_RE = re.compile(r"^(?:UNIT|BIG IDEA)\s+(\d{1,2})\b[\s:.\-–—]*(.*)$", re.I)


def clean(text: str) -> str:
    text = (
        text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
        .replace("–", "-").replace("—", "-").replace("ﬁ", "fi").replace("ﬂ", "fl")
        .replace(" ", " ")
    )
    return re.sub(r"\s+", " ", text).strip()


def _is_stop(line: str) -> bool:
    low = line.lower()
    if not line or low.startswith(_STOP_PREFIXES):
        return True
    letters = [ch for ch in line if ch.isalpha()]
    return bool(letters) and len(letters) > 3 and all(ch.isupper() for ch in letters)


def _followed_by_label(lines: list[str], j: int) -> bool:
    while j < len(lines) and not lines[j]:
        j += 1
    return j >= len(lines) or _is_stop(lines[j])


def _heading_title(lines: list[str], i: int, rest: str) -> str:
    """Title after a TOPIC/UNIT heading: on the same line or the next, plus
    one continuation line when the first part clearly runs on."""
    j = i + 1
    title = rest
    if not title:
        while j < len(lines) and not lines[j]:
            j += 1
        if j >= len(lines) or _is_stop(lines[j]):
            return ""
        title = lines[j]
        j += 1
    while j < len(lines) and not lines[j]:
        j += 1
    if j < len(lines) and not _is_stop(lines[j]):
        last = title.rsplit(" ", 1)[-1].lower()
        nxt = lines[j]
        runs_on = title.endswith((":", ",", "-", "/")) or last in _JOINERS or nxt[:1].islower()
        # A wrapped title: short, no sentence full stop, and the heading
        # is followed by a section label rather than body text.
        short = len(title) + len(nxt) <= 120 and not nxt.endswith(".")
        if short and (runs_on or _followed_by_label(lines, j + 1)):
            title = f"{title} {nxt}"
    return clean(title)


def parse_ced_text(text: str) -> dict:
    """{"units": {n: title}, "topics": {"n.m": title}} from CED text; the
    most frequent spelling of each heading wins (headings repeat in
    page headers and tables)."""
    lines = [clean(l) for l in text.splitlines()]
    topic_votes: dict[str, Counter] = {}
    unit_votes: dict[int, Counter] = {}
    for i, line in enumerate(lines):
        m = TOPIC_RE.match(line)
        if m:
            title = _heading_title(lines, i, m.group(2))
            if len(title) > 2:
                topic_votes.setdefault(m.group(1), Counter())[title] += 1
            continue
        m = UNIT_RE.match(line)
        if m:
            title = _heading_title(lines, i, m.group(2))
            if len(title) > 2 and not title[:1].isdigit():
                unit_votes.setdefault(int(m.group(1)), Counter())[title] += 1
    return {
        "units": {n: _best(c) for n, c in unit_votes.items()},
        "topics": {code: _best(c) for code, c in topic_votes.items()},
    }


def _best(votes: Counter) -> str:
    # Mixed case beats ALL CAPS (page headers), then the most frequent.
    return max(votes.items(), key=lambda kv: (not kv[0].isupper(), kv[1]))[0]


def _same(a: str, b: str) -> bool:
    key = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("^", ""))  # noqa: E731
    return key(a) == key(b)


def _code_key(code: str) -> tuple[int, int]:
    a, b = code.split(".")
    return int(a), int(b)


def merge(doc: dict, found: dict) -> list[str]:
    """Update doc in place from parse_ced_text output; return a report."""
    report: list[str] = []
    units = {u["number"]: u for u in doc.get("units") or []}
    for n, title in sorted(found["units"].items()):
        u = units.get(n)
        if u is None:
            report.append(f"  + unit {n} {title} (new)")
            u = {"number": n, "title": title, "topics": []}
            doc.setdefault("units", []).append(u)
            units[n] = u
        elif not _same(u["title"], title):
            report.append(f"  ~ unit {n}: {u['title']!r} -> {title!r}")
            u["title"] = title
    for code, title in sorted(found["topics"].items(), key=lambda kv: _code_key(kv[0])):
        n = _code_key(code)[0]
        u = units.get(n)
        if u is None:
            report.append(f"  ? topic {code} {title!r} has no unit {n}; skipped")
            continue
        t = next((t for t in u["topics"] if t["code"] == code), None)
        if t is None:
            report.append(f"  + topic {code} {title} (new)")
            u["topics"].append({"code": code, "title": title})
            u["topics"].sort(key=lambda t: _code_key(t["code"]))
            continue
        if not _same(t["title"], title):
            report.append(f"  ~ {code}: {t['title']!r} -> {title!r}")
            t["title"] = title
        t.pop("unverified", None)
    doc["units"].sort(key=lambda u: u["number"])
    for u in doc["units"]:
        if u["number"] not in found["units"]:
            report.append(f"  ! unit {u['number']} not seen in the CED text")
        for t in u["topics"]:
            if t["code"] not in found["topics"]:
                report.append(f"  ! topic {t['code']} not seen in the CED text")
    return report


def pdf_text(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        sys.exit("This script needs pypdf: pip install pypdf")
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def download(url: str, course_id: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    target = CACHE / f"{course_id}.pdf"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp:  # noqa: S310 - fixed College Board URLs
        data = resp.read()
    if not data.startswith(b"%PDF"):
        raise RuntimeError(f"{url} did not return a PDF")
    target.write_bytes(data)
    return target


def write_index(courses: list[dict]) -> None:
    index = {
        "about": (
            "AP course structure (units and topics) from the College Board Course and "
            "Exam Descriptions. One file per course; refresh with scripts/fetch_curriculum.py."
        ),
        "courses": [
            {
                "id": d["id"],
                "name": d["name"],
                "ced": d.get("ced", ""),
                "units": len(d["units"]),
                "topics": sum(len(u["topics"]) for u in d["units"]),
            }
            for d in courses
        ],
    }
    (CURRICULUM / "index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("courses", nargs="*", help="course ids (default: all in curriculum/index.json)")
    ap.add_argument("--check", action="store_true", help="report differences, write nothing")
    ap.add_argument("--pdf", action="append", default=[], metavar="ID=PATH", help="use a local CED PDF")
    args = ap.parse_args(argv)

    order = [c["id"] for c in json.loads((CURRICULUM / "index.json").read_text(encoding="utf-8"))["courses"]]
    wanted = args.courses or order
    local = dict(item.split("=", 1) for item in args.pdf)
    failed = 0
    docs = {cid: json.loads((CURRICULUM / f"{cid}.json").read_text(encoding="utf-8")) for cid in order}
    for cid in wanted:
        doc = docs.get(cid)
        if doc is None:
            print(f"{cid}: no curriculum/{cid}.json")
            failed += 1
            continue
        try:
            path = Path(local[cid]).expanduser() if cid in local else download(doc["sources"]["ced_pdf"], cid)
            found = parse_ced_text(pdf_text(path))
        except Exception as exc:  # noqa: BLE001 - report and go on to the next course
            print(f"{cid}: FAILED ({exc})")
            failed += 1
            continue
        report = merge(doc, found)
        print(f"{cid}: {len(found['units'])} units, {len(found['topics'])} topics found")
        for line in report:
            print(line)
        if not args.check:
            doc["fetched"] = dt.date.today().isoformat()
            (CURRICULUM / f"{cid}.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not args.check:
        write_index([docs[cid] for cid in order])
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
