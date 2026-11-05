"""AP course structure (College Board Course and Exam Descriptions) and
the "covered so far" grounding the tutor gets once it knows the course
and unit.

Data: curriculum/<course id>.json, one file per AP course (units in the
order the CED teaches them, topics with their CED codes and titles,
source URLs). Refresh with scripts/fetch_curriculum.py. Only the
structure is stored, not CED prose. Format: docs/CURRICULUM_GROUNDING.md.

The tutor learns the level three ways: a practice pick (practice.py,
unit ids like "calc-2"), the Courses menu (same path), or by calling
setCourseUnit when the page or the student shows the course and unit.
Each time the level changes it gets grounding_note(): the topics up to
and including that unit, the later units it must not draw on, and what
the course assumes from before. GROUNDING_RULES in the system prompt
says how to use it.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

CURRICULUM_DIR = Path(__file__).resolve().parent.parent / "curriculum"

TOOL_NAME = "setCourseUnit"

# Later units listed topic by topic in the note (the rest by title only),
# so the tutor can recognise a later method by name without a huge note.
LATER_UNITS_WITH_TOPICS = 1


@dataclass(frozen=True)
class Topic:
    code: str
    title: str
    bc_only: bool = False


@dataclass(frozen=True)
class Unit:
    number: int
    title: str
    topics: tuple[Topic, ...]
    bc_only: bool = False
    assessed: bool = True


@dataclass(frozen=True)
class Course:
    id: str
    name: str
    ced: str
    sources: dict
    aliases: tuple[str, ...]
    assumes: str
    units: tuple[Unit, ...]
    unit_word: str = "Unit"
    any_order: bool = False
    legacy_units: dict | None = None

    def unit(self, number: int) -> Unit | None:
        return next((u for u in self.units if u.number == number), None)


@dataclass(frozen=True)
class Level:
    """Where the student is: a course, a unit, and for AP Calculus
    whether it is AB (BC-only topics then never count as covered)."""

    course: Course
    unit: Unit
    ab: bool = False

    @property
    def key(self) -> tuple[str, int, bool]:
        return (self.course.id, self.unit.number, self.ab)

    @property
    def label(self) -> str:
        name = self.course.name
        if self.course.id == "calc" and (self.ab or self.unit.bc_only):
            name = "AP Calculus AB" if self.ab else "AP Calculus BC"
        return f"{name}, {self.course.unit_word} {self.unit.number}: {self.unit.title}"


def _course_from_json(doc: dict) -> Course:
    units = []
    for u in doc.get("units") or []:
        topics = tuple(
            Topic(str(t["code"]), str(t["title"]), bool(t.get("bc_only"))) for t in u.get("topics") or []
        )
        units.append(
            Unit(int(u["number"]), str(u["title"]), topics, bool(u.get("bc_only")), u.get("assessed", True) is not False)
        )
    return Course(
        id=str(doc["id"]),
        name=str(doc["name"]),
        ced=str(doc.get("ced") or ""),
        sources=dict(doc.get("sources") or {}),
        aliases=tuple(str(a).lower() for a in doc.get("aliases") or []),
        assumes=str(doc.get("assumes") or ""),
        units=tuple(units),
        unit_word=str(doc.get("unit_word") or "Unit"),
        any_order=bool(doc.get("any_order")),
        legacy_units=doc.get("legacy_units"),
    )


@lru_cache(maxsize=4)
def load_courses(directory: str = str(CURRICULUM_DIR)) -> dict[str, Course]:
    """Every course in curriculum/, keyed by id, in index.json order."""
    root = Path(directory)
    try:
        order = [c["id"] for c in json.loads((root / "index.json").read_text(encoding="utf-8"))["courses"]]
    except (OSError, ValueError, KeyError, TypeError):
        order = []
    courses: dict[str, Course] = {}
    for path in sorted(root.glob("*.json")):
        if path.name == "index.json":
            continue
        try:
            course = _course_from_json(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError, TypeError):
            continue
        courses[course.id] = course
    rank = {cid: i for i, cid in enumerate(order)}
    return dict(sorted(courses.items(), key=lambda kv: rank.get(kv[0], len(rank))))


def _norm(value: Any) -> str:
    text = str(value or "").lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9.]+", " ", text)
    text = re.sub(r"\bap\b", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def find_course(query: Any, courses: dict[str, Course] | None = None) -> tuple[Course | None, bool]:
    """(course, ab) for a name like 'AP Calculus AB', 'precalc', 'Physics C: E&M'.
    The longest matching name or alias wins, so 'precalculus' is not
    'calculus' and 'physics c mechanics' is not 'physics'."""
    courses = courses if courses is not None else load_courses()
    q = _norm(query)
    if not q:
        return None, False
    ab = bool(re.search(r"\bab\b", q)) and not re.search(r"\bbc\b", q)
    if q in courses:
        return courses[q], ab
    best, best_len = None, 0
    for c in courses.values():
        for name in (c.id.replace("-", " "), _norm(c.name), *(_norm(a) for a in c.aliases)):
            if not name:
                continue
            if q == name or re.search(rf"(^|\s){re.escape(name)}($|\s)", q):
                if len(name) > best_len:
                    best, best_len = c, len(name)
    return best, ab if best is not None and best.id == "calc" else False


def find_unit(course: Course, query: Any) -> Unit | None:
    """A unit by number ('2', 'unit 2', 'Unit 2: ...') or by title words."""
    q = _norm(query)
    if not q:
        return None
    m = re.match(r"^(?:unit|big idea|u)?\s*(\d{1,2})\b", q)
    if m:
        return course.unit(int(m.group(1)))
    qwords = set(q.split())
    best, best_score = None, 0.0
    for u in course.units:
        words = set(_norm(u.title).split())
        score = len(qwords & words) / max(1, len(qwords))
        if score > best_score:
            best, best_score = u, score
    return best if best_score >= 0.6 else None


def resolve(course_query: Any, unit_query: Any, courses: dict[str, Course] | None = None) -> Level | None:
    course, ab = find_course(course_query, courses)
    if course is None:
        return None
    unit = find_unit(course, unit_query)
    if unit is None:
        return None
    if ab and unit.bc_only:
        ab = False  # a BC unit picked under 'AB': treat it as BC
    return Level(course, unit, ab)


# Practice unit ids (practice.py, from the animation library's unit names)
# by course prefix. The Stats library still uses the 2020 nine-unit
# numbering, mapped through stats.json legacy_units.
_PRACTICE_PREFIX = {"precalc": "precalc", "calc": "calc", "stats": "stats"}


def level_for_practice_unit(unit_id: Any, courses: dict[str, Course] | None = None) -> Level | None:
    m = re.match(r"^([a-z0-9-]+?)-(\d+)$", str(unit_id or "").strip().lower())
    if not m:
        return None
    courses = courses if courses is not None else load_courses()
    course = courses.get(_PRACTICE_PREFIX.get(m.group(1), m.group(1)))
    if course is None:
        return None
    number = int(m.group(2))
    legacy = (course.legacy_units or {}).get("map") or {}
    if str(number) in legacy:
        number = int(legacy[str(number)]["unit"])
    unit = course.unit(number)
    return Level(course, unit) if unit is not None else None


def _counts(level: Level, topic: Topic, unit: Unit) -> bool:
    return not (level.ab and (topic.bc_only or unit.bc_only))


def covered_units(level: Level) -> list[tuple[Unit, list[Topic]]]:
    """Units up to and including the student's, with the topics that
    count as covered (BC-only ones dropped for AB)."""
    out = []
    for u in level.course.units:
        if u.number > level.unit.number:
            break
        if level.ab and u.bc_only:
            continue
        out.append((u, [t for t in u.topics if _counts(level, t, u)]))
    return out


def later_units(level: Level) -> list[Unit]:
    return [u for u in level.course.units if u.number > level.unit.number and not (level.ab and u.bc_only)]


def _topic_list(topics: list[Topic] | tuple[Topic, ...]) -> str:
    return "; ".join(f"{t.code} {t.title}" for t in topics)


def grounding_note(level: Level) -> str:
    """What the tutor is told when the level becomes known or changes."""
    c, u = level.course, level.unit
    word = c.unit_word
    lines = [f"Course level: {level.label} (College Board CED, {c.ced})."]
    if c.assumes:
        lines.append(f"Known from before this course: {c.assumes}")
    covered = covered_units(level)
    earlier = [(cu, ts) for cu, ts in covered if cu.number != u.number]
    current = next((ts for cu, ts in covered if cu.number == u.number), list(u.topics))
    if c.any_order:
        lines.append(
            f"{word}s in this course can be taught in any order, so only this one is "
            f"sure to be covered: {_topic_list(current)}."
        )
    else:
        if earlier:
            lines.append("Covered in earlier units: " + " | ".join(
                f"{word} {cu.number} {cu.title}: {_topic_list(ts)}" for cu, ts in earlier
            ) + ".")
        lines.append(f"This {word.lower()} ({word} {u.number}): {_topic_list(current)}.")
        later = later_units(level)
        if later:
            parts = []
            for i, lu in enumerate(later):
                if i < LATER_UNITS_WITH_TOPICS:
                    shown = [t for t in lu.topics if _counts(level, t, lu)]
                    parts.append(f"{word} {lu.number} {lu.title} ({_topic_list(shown)})")
                else:
                    parts.append(f"{word} {lu.number} {lu.title}")
            lines.append("Not covered yet (later): " + " | ".join(parts) + ".")
    if level.ab:
        lines.append("This is AB: BC-only topics (integration by parts, partial fractions, improper integrals, Euler's method, logistic models, arc length, parametric/polar/vector, series) are not part of it.")
    lines.append(
        "Ground every hint, tip, example, explanation and board only on the covered "
        "topics above and what the course assumes. Don't use a method, rule, formula "
        "or term from a later unit or a later course, even when it would be quicker; "
        "take the route this unit teaches. If the student brings up a later method "
        "themselves, you can accept it, but don't introduce one."
    )
    return " ".join(lines)


def tool_result(course_query: Any, unit_query: Any) -> tuple[Level | None, dict]:
    """Answer to setCourseUnit: the grounding, or what went wrong."""
    courses = load_courses()
    course, _ab = find_course(course_query, courses)
    if course is None:
        return None, {
            "ok": False,
            "error": "Unknown course. AP courses: " + ", ".join(c.name for c in courses.values()),
        }
    level = resolve(course_query, unit_query, courses)
    if level is None:
        return None, {
            "ok": False,
            "error": f"Unknown unit for {course.name}. Units: "
            + "; ".join(f"{u.number} {u.title}" for u in course.units),
        }
    return level, {"ok": True, "level": level.label, "grounding": grounding_note(level)}


def course_names(courses: dict[str, Course] | None = None) -> str:
    courses = courses if courses is not None else load_courses()
    return ", ".join(c.name for c in courses.values())


GROUNDING_RULES = (
    "\n\nAP courses, what the student has covered:\n"
    "- When the work is from an AP course, ground your help in what the student "
    "has already covered. A note starting 'Course level:' gives the course and "
    "unit, the College Board topics up to that unit, and the later units. Use "
    "only those topics and what the course assumes: no methods from later units "
    "or later courses (no derivatives or limits in AP Precalculus; no L'Hospital's "
    "rule before Calculus unit 4; no calculus in AP Physics 1 or 2). If the quick "
    "way needs something later, use the way their unit teaches. If they use a "
    "later method themselves, accept it, but don't introduce one.\n"
    f"- When the page or the student shows which AP course and unit this is (a "
    f"worksheet header, 'we're on unit 3 of AP Chem', the textbook section), call "
    f"{TOOL_NAME} with the course and unit, quietly, without saying so; again when "
    "it changes. A practice pick sets it for you. If it's clearly AP work and you "
    "can't tell the unit, you may ask once, briefly, which unit they're on; "
    "otherwise just help, keeping to the basic methods of the topic in front of you."
)
