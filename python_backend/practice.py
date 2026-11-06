"""Practice mode: the tutor offers the courses we have catalogued and
poses problems from the unit the student picks.

The catalogue is the animation library's index (animation_library/
index.json): its units are the College Board course units, so practice
stays on standard material. Courses (COURSES) are worked out from the
unit-name prefixes ("Calc N", "Chem N", "Mech N"...) and each scene's
course list; a Calc unit whose animations are all BC-only is marked BC.

Problems come from the hand-written bank (practice_problems.py), a few
per unit at three levels. When a unit's stored problems are used up, or
the student wants a topic the bank doesn't have, the tool tells the live
tutor to write one in the same style and pass it back as ownProblem, so
it still goes on the board the same way. No extra model call.

The live model's showPracticeMenu / givePracticeProblem calls (declared
in tutor_mode.py, answered in run_server_tools) and taps on the board's
picker (practice_pick) are both handled by tutor_session.py, which sends the board (practice_board) and
the tool result or note. Board shapes must match frontend/board-render.js
(practiceBoard).

Each pick from a new unit also carries the College Board "covered so
far" grounding for it (curriculum.py), so hints and the tutor's own
problems stay within the units the student has done. The tutor's
setCourseUnit call (homework, not practice) is answered here too.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from . import curriculum, mastery as kt, skill_tree
from .practice_problems import PROBLEMS

INDEX_PATH = Path(__file__).resolve().parent.parent / "animation_library" / "index.json"

MENU_TOOL_NAME = "showPracticeMenu"
PROBLEM_TOOL_NAME = "givePracticeProblem"
RESULT_TOOL_NAME = "recordPracticeResult"
PRACTICE_TOOL_NAMES = frozenset({MENU_TOOL_NAME, PROBLEM_TOOL_NAME, RESULT_TOOL_NAME})
OUTCOMES = tuple(kt.OUTCOMES)  # alone, hints, shown_steps, skipped

@dataclass(frozen=True)
class CourseDef:
    """A practice course: which library units feed it.

    A library entry joins the course when its unit name starts with one of
    ``prefixes`` and its META "courses" list names one of ``names``. That
    lets two courses share scenes: the Mech units belong to both AP Physics
    1 and AP Physics C: Mechanics, Micro 1 to both economics courses."""

    id: str  # matches curriculum/<id>.json
    name: str  # on the board
    prefixes: tuple[str, ...]
    names: tuple[str, ...]
    blurb: str
    aliases: tuple[str, ...] = ()  # phrases a student might say


COURSES = (
    CourseDef("precalc", "AP Precalculus", ("Precalc",), ("AP Precalculus",),
              "Functions, exponentials and logs, trig and polar",
              ("precalc", "precalculus", "pre-calc", "pre-calculus", "pre calc")),
    CourseDef("calc", "AP Calculus AB / BC", ("Calc",), ("AP Calculus AB", "AP Calculus BC"),
              "Limits, derivatives, integrals, and series for BC", ("calc", "calculus", "ab", "bc")),
    CourseDef("stats", "AP Statistics", ("Stats",), ("AP Statistics",),
              "Data, probability, sampling and inference", ("stats", "statistics", "stat")),
    CourseDef("physics-1", "AP Physics 1", ("Mech",), ("AP Physics 1",),
              "Motion, forces, energy, momentum, rotation, fluids", ("physics 1", "physics one", "physics")),
    CourseDef("physics-2", "AP Physics 2", ("Phys",), ("AP Physics 2",),
              "Thermo, electricity, magnetism, optics, modern", ("physics 2", "physics two")),
    CourseDef("physics-c-mech", "AP Physics C: Mechanics", ("Mech",), ("AP Physics C: Mechanics",),
              "Calculus-based mechanics", ("physics c mechanics", "physics c mech", "c mechanics", "c mech",
                                           "physics c")),
    CourseDef("physics-c-em", "AP Physics C: E&M", ("EM",), ("AP Physics C: Electricity and Magnetism",),
              "Calculus-based electricity and magnetism",
              ("physics c e&m", "physics c em", "e&m", "electricity and magnetism", "c e&m")),
    CourseDef("chemistry", "AP Chemistry", ("Chem",), ("AP Chemistry",),
              "Atoms, bonding, reactions, kinetics, equilibrium", ("chemistry", "chem")),
    CourseDef("biology", "AP Biology", ("Bio",), ("AP Biology",),
              "Cells, energy, genetics, evolution, ecology", ("biology", "bio")),
    CourseDef("environmental-science", "AP Environmental Science", ("EnvSci",), ("AP Environmental Science",),
              "Ecosystems, populations, resources, pollution", ("environmental science", "environmental", "apes",
                                                                "env sci", "envsci")),
    CourseDef("computer-science-a", "AP Computer Science A", ("CSA",), ("AP Computer Science A",),
              "Java: objects, loops, classes, arrays", ("computer science a", "csa", "cs a", "java")),
    CourseDef("computer-science-principles", "AP Computer Science Principles", ("CSP",),
              ("AP Computer Science Principles",), "Data, algorithms, networks, impact",
              ("computer science principles", "csp", "cs principles")),
    CourseDef("microeconomics", "AP Microeconomics", ("Micro",), ("AP Microeconomics",),
              "Markets, costs, competition, market failure", ("microeconomics", "micro", "micro econ")),
    CourseDef("macroeconomics", "AP Macroeconomics", ("Micro", "Macro"), ("AP Macroeconomics",),
              "GDP, inflation, AD-AS, money, policy, trade", ("macroeconomics", "macro", "macro econ")),
    CourseDef("psychology", "AP Psychology", ("Psych",), ("AP Psychology",),
              "Brain, cognition, learning, social, health", ("psychology", "psych")),
    CourseDef("human-geography", "AP Human Geography", ("HuGeo",), ("AP Human Geography",),
              "Population, culture, politics, cities, development",
              ("human geography", "human geo", "hug", "geography")),
    CourseDef("us-government", "AP US Government and Politics", ("Gov",),
              ("AP United States Government and Politics",), "Constitution, branches, rights, participation",
              ("us government", "u.s. government", "government", "gov", "us gov", "apush gov", "politics")),
    CourseDef("music-theory", "AP Music Theory", ("Music",), ("AP Music Theory",),
              "Scales, keys, chords", ("music theory", "music")),
)

# How the course picker groups and names courses. The board shows the
# subject headings in this order and the short names on the tiles (the
# heading already says AP); everything else keeps the full name.
SUBJECTS = ("Math", "Science", "Computer science", "Social science", "Arts")
COURSE_SUBJECT = {
    "precalc": "Math", "calc": "Math", "stats": "Math",
    "physics-1": "Science", "physics-2": "Science", "physics-c-mech": "Science", "physics-c-em": "Science",
    "chemistry": "Science", "biology": "Science", "environmental-science": "Science",
    "computer-science-a": "Computer science", "computer-science-principles": "Computer science",
    "microeconomics": "Social science", "macroeconomics": "Social science", "psychology": "Social science",
    "human-geography": "Social science", "us-government": "Social science",
    "music-theory": "Arts",
}
COURSE_SHORT = {
    "precalc": "Precalculus", "calc": "Calculus AB / BC", "stats": "Statistics",
    "physics-1": "Physics 1", "physics-2": "Physics 2", "physics-c-mech": "Physics C: Mechanics",
    "physics-c-em": "Physics C: E&M", "chemistry": "Chemistry", "biology": "Biology",
    "environmental-science": "Environmental Science", "computer-science-a": "Computer Science A",
    "computer-science-principles": "CS Principles", "microeconomics": "Microeconomics",
    "macroeconomics": "Macroeconomics", "psychology": "Psychology", "human-geography": "Human Geography",
    "us-government": "US Government", "music-theory": "Music Theory",
}

LEVEL_NAMES = {1: "warm-up", 2: "standard", 3: "exam style"}
DIFFICULTIES = ("easier", "same", "harder")
MAX_OWN_PROBLEM = 600

_UNIT_NAME = re.compile(r"^\s*([A-Za-z]+)\s+(\d+)\s*:\s*(.+?)\s*$")


@dataclass(frozen=True)
class Unit:
    id: str  # "calc-2"
    course: str  # "calc"
    number: int
    name: str  # "Calc 2: Differentiation, definition and basic rules"
    title: str  # "Differentiation, definition and basic rules"
    topics: tuple[str, ...]  # catalogued ideas (animation titles)
    bc_only: bool = False

    @property
    def label(self) -> str:
        return f"Unit {self.number}"


@dataclass(frozen=True)
class Course:
    id: str
    name: str
    blurb: str
    units: tuple[Unit, ...]


@dataclass
class Catalog:
    courses: tuple[Course, ...]
    units: dict[str, Unit]
    problems: list[dict]

    def course(self, query: Any) -> Course | None:
        q = _norm(query)
        if not q:
            return None
        for c in self.courses:
            if q in (c.id, _norm(c.name)) or q.replace("ap ", "", 1) in (c.id, _norm(c.name).replace("ap ", "", 1)):
                return c
        # Longest alias phrase found in the query wins ("physics c mechanics"
        # over "physics"; "precalculus" over "calc").
        best, best_len = None, 0
        for c in self.courses:
            d = COURSE_DEFS.get(c.id)
            for alias in d.aliases if d else ():
                if len(alias) > best_len and re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", q):
                    best, best_len = c, len(alias)
        return best

    def unit(self, query: Any, course: Course | None = None) -> Unit | None:
        """A unit by id ('calc-2'), name ('Calc 2', 'chemistry unit 7',
        'unit 2' within a course) or best word overlap with its name and
        topics."""
        q = _norm(query)
        if not q:
            return None
        if q in self.units:
            return self.units[q]
        m = re.match(r"^(.*?)\s*(?:\bunit\b)?\s*-?\s*(\d+)\s*(?::.*)?$", q)
        if m:
            prefix = m.group(1).strip(" -:")
            number = int(m.group(2))
            cands: list[Course] = []
            if prefix:
                named = self.course(prefix)
                if named is not None:
                    cands.append(named)
                # unit-name prefixes ("Mech 3", "Phys 9", "EM 8")
                cands += [c for c in self.courses
                          if prefix in {p.lower() for p in COURSE_DEFS[c.id].prefixes} and c not in cands]
            elif course is not None:
                cands.append(course)
            for c in cands:
                uid = f"{c.id}-{number}"
                if uid in self.units:
                    return self.units[uid]
            if cands:
                return None
        qwords = set(_words(q))
        best, best_score = None, 0.0
        for u in self.units.values():
            if course is not None and u.course != course.id:
                continue
            uwords = set(_words(u.title)) | {w for t in u.topics for w in _words(t)}
            score = len(qwords & uwords) / max(1, len(qwords))
            if score > best_score:
                best, best_score = u, score
        return best if best_score >= 0.5 else None

    def unit_problems(self, unit: Unit) -> list[dict]:
        return [p for p in self.problems if unit.id in _problem_units(p)]

    def course_list(self) -> str:
        """Short text for the system prompt."""
        return "; ".join(f"{c.name} ({len(c.units)} units)" for c in self.courses)


def _norm(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


_STOP = frozenset(
    "a an and the of for to in on with by from is are what how why do i me my "
    # words in many CED unit titles ("Patterns and Processes", "Properties")
    "pattern process processe unit".split()
)


def _words(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in _STOP or len(w) < 2:
            continue
        w = w[:-1] if len(w) > 4 and w.endswith("s") else w
        if w not in _STOP:
            out.append(w)
    return out


def _problem_units(p: dict) -> tuple[str, ...]:
    """The unit a bank problem belongs to plus any it also suits."""
    return (str(p.get("unit") or ""), *(str(u) for u in p.get("also") or ()))


COURSE_DEFS = {c.id: c for c in COURSES}


def build_catalog(index: dict, problems: list[dict]) -> Catalog:
    by_unit: dict[str, dict] = {}
    for entry in index.get("animations") or []:
        m = _UNIT_NAME.match(str(entry.get("unit") or ""))
        if not m:
            continue
        prefix, number, title = m.group(1), int(m.group(2)), m.group(3)
        names = set(entry.get("courses") or [])
        for course in COURSES:
            if prefix.lower() not in {p.lower() for p in course.prefixes} or not names & set(course.names):
                continue
            uid = f"{course.id}-{number}"
            slot = by_unit.setdefault(
                uid,
                {"course": course.id, "number": number, "name": f"{course.name} Unit {number}: {title}",
                 "title": title, "topics": [], "courses": set()},
            )
            if course.id in ("precalc", "calc", "stats"):
                slot["name"] = entry["unit"]  # "Calc 2: ..." as before
            slot["topics"].append(str(entry.get("title") or ""))
            slot["courses"].update(names)
    order = {c.id: i for i, c in enumerate(COURSES)}
    units: dict[str, Unit] = {}
    for uid, s in sorted(by_unit.items(), key=lambda kv: (order[kv[1]["course"]], kv[1]["number"])):
        bc_only = s["course"] == "calc" and "AP Calculus AB" not in s["courses"]
        units[uid] = Unit(uid, s["course"], s["number"], s["name"], s["title"], tuple(s["topics"]), bc_only)
    courses = tuple(
        Course(c.id, c.name, c.blurb, tuple(u for u in units.values() if u.course == c.id))
        for c in COURSES
    )
    courses = tuple(c for c in courses if c.units)
    return Catalog(courses, units, [p for p in problems if any(u in units for u in _problem_units(p))])


@lru_cache(maxsize=1)
def load_catalog(path: str = str(INDEX_PATH)) -> Catalog:
    try:
        index = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        index = {}
    return build_catalog(index, PROBLEMS)


# ---- boards (rendered by frontend/board-render.js practiceBoard) ----


def _course_item(c: Course) -> dict:
    d = COURSE_DEFS.get(c.id)
    return {
        "course": c.id,
        "label": COURSE_SHORT.get(c.id, c.name),
        "sub": c.blurb,
        "badge": f"{len(c.units)} units",
        "group": COURSE_SUBJECT.get(c.id, "Other"),
        # what the board's search box also matches
        "keywords": " ".join((c.name, *(d.aliases if d else ()))),
    }


def courses_board(catalog: Catalog) -> dict:
    """The course picker, grouped by subject (SUBJECTS order, then any
    course without a subject under "Other")."""
    rank = {s: i for i, s in enumerate(SUBJECTS)}
    items = sorted(
        (_course_item(c) for c in catalog.courses),
        key=lambda it: rank.get(it["group"], len(SUBJECTS)),
    )  # stable: courses keep COURSES order within a subject
    return {
        "kind": "practice_menu",
        "title": "Which AP course?",
        "items": items,
        "caption": "Tap one, or just tell me.",
    }


def units_board(course: Course, states: dict[str, str] | None = None) -> dict:
    """A course's unit picker. ``states`` (unit id: new / working /
    getting / got, from mastery) puts a dot on each tile."""
    items = [
        {
            "unit": u.id,
            "kicker": u.label,
            "label": u.title,
            "sub": ", ".join(u.topics[:3]) + ("…" if len(u.topics) > 3 else ""),
            "badge": "BC only" if u.bc_only else "",
            **({"state": states[u.id]} if states and u.id in states else {}),
        }
        for u in course.units
    ]
    items.append({"back": True, "kicker": "", "label": "← Other courses", "sub": "", "badge": ""})
    return {
        "kind": "practice_menu",
        "title": course.name,
        "items": items,
        "caption": "Pick a unit: tap it or say it.",
    }


def problem_board(unit: Unit, course: Course | None, text: str, level: int | None) -> dict:
    head = f"{course.name if course else ''} · {unit.label}: {unit.title}".strip(" ·")
    return {
        "kind": "practice_problem",
        "heading": head,
        "level": LEVEL_NAMES.get(level or 0, ""),
        "content": text,
        "caption": "Work it out on your paper. Tell me when you want me to look.",
    }


def unit_states(catalog: Catalog, mastery: dict[str, Any]) -> dict[str, str]:
    """Each practice unit's mastery state (for the unit tiles' dots)."""
    if not mastery:
        return {}
    tree = skill_tree.load_tree()
    out = {}
    for uid in catalog.units:
        skills = skill_tree.skills_for_practice_unit(uid, tree)
        if skills:
            out[uid] = kt.unit_rollup(mastery, skills)["state"]
    return out


def catalog_boards(catalog: Catalog | None = None, mastery: dict[str, Any] | None = None) -> dict:
    """Every picker board, for the top bar's Courses menu before a
    session starts (GET /api/practice/catalog?learner=)."""
    catalog = catalog or load_catalog()
    states = unit_states(catalog, mastery or {})
    return {
        "courses": courses_board(catalog),
        "units": {c.id: units_board(c, states) for c in catalog.courses},
    }


def _own_id(text: str) -> str:
    from .learners import own_problem_id

    return own_problem_id(text)


# ---- what the tutor is told ----

MENU_NOTE = (
    "It is on the board, where the student can tap a choice. Say one short "
    "sentence (they can tap or tell you); don't read the whole list out. Then "
    "wait."
)

PROBLEM_NOTE = (
    "This problem is on the board now. The answer is only for you, to check "
    "their work: never say it, show it or hint it away. Read the problem out "
    "in a sentence, say they can work it on paper, then stop and wait. Don't "
    "give hints until they ask, are stuck, or their page shows a mistake."
)


RESULT_NOTE = (
    f" When this problem is over (solved, or they move on), call {RESULT_TOOL_NAME} "
    "once, quietly, with how it went."
)


def own_problem_message(unit: Unit, examples: list[dict], topic: str, done_before: list[str] | None = None) -> str:
    style = " | ".join(p["problem"] for p in examples[:3])
    about = f" on '{topic}'" if topic else ""
    before = (
        " This student already did these ones you wrote, so write a different one: "
        + " | ".join(done_before) + "."
        if done_before else ""
    )
    return (
        f"No stored problem left{about} for {unit.name}. Write one yourself: "
        f"standard {unit.name.split(':')[0]} material using only topics covered "
        f"up to this unit, at the level asked, in "
        f"the style of these: {style}. Work out its answer for yourself first. "
        f"Then call {PROBLEM_TOOL_NAME} again with the same unit and the "
        "problem as ownProblem (plain words, math in $...$). Say nothing about "
        "this; if you need a moment, say 'let me find you a good one'."
        + before
    )


def unit_summary(unit: Unit) -> dict:
    return {
        "unit": unit.id,
        "name": unit.name,
        "topics": list(unit.topics),
        **({"bcOnly": True} if unit.bc_only else {}),
    }


@dataclass
class PracticeSession:
    """Practice state for one live session: which problems were used, the
    level of the last one, and (with a ``learner``, a
    learners.LearnerHistory) every problem they did before and how well
    they know each skill (mastery.py)."""

    catalog: Catalog = field(default_factory=load_catalog)
    used: set[str] = field(default_factory=set)
    level: int | None = None
    current: dict | None = None
    course: Course | None = None
    # Course level the tutor was last grounded on (curriculum.Level), from
    # a practice pick or setCourseUnit; the note is sent once per change.
    course_level: Any = None
    learner: Any = None
    # The problem on the board still needs a recordPracticeResult.
    result_owed: bool = False
    _mastery: dict | None = None

    def _ground(self, level: Any) -> str:
        """Grounding note when the level changed, else ''."""
        if level is None:
            return ""
        if self.course_level is not None and self.course_level.key == level.key:
            return ""
        self.course_level = level
        return curriculum.grounding_note(level)

    def _ground_unit(self, unit: Unit) -> dict:
        try:
            note = self._ground(curriculum.level_for_practice_unit(unit.id))
        except Exception:  # noqa: BLE001 - grounding must never break practice
            note = ""
        return {"grounding": note} if note else {}

    def set_course_unit(self, course: Any, unit: Any) -> tuple[None, dict]:
        """setCourseUnit: the tutor saw which AP course and unit this is."""
        level, result = curriculum.tool_result(course, unit)
        if level is None:
            return None, result
        if self.course_level is not None and self.course_level.key == level.key:
            return None, {"ok": True, "level": level.label, "note": "Already set: keep to the same covered topics."}
        self.course_level = level
        return None, result

    # Each method returns (board or None, result for the tutor).

    def menu(self, course_query: Any = None) -> tuple[dict | None, dict]:
        if not self.catalog.courses:
            return None, {"ok": False, "error": "No courses are catalogued here."}
        if course_query:
            course = self.catalog.course(course_query)
            if course is None:
                return None, {
                    "ok": False,
                    "error": "No such course. Courses: " + ", ".join(c.name for c in self.catalog.courses),
                }
            self.course = course
            return units_board(course, self.unit_states()), {
                "ok": True,
                "shown": f"the units of {course.name}",
                "units": [unit_summary(u) for u in course.units],
                "note": MENU_NOTE,
            }
        self.course = None
        return courses_board(self.catalog), {
            "ok": True,
            "shown": "the course list",
            "courses": [c.name for c in self.catalog.courses],
            "note": MENU_NOTE,
        }

    # ---- the learner ----

    def mastery(self) -> dict:
        if self.learner is None:
            return {}
        if self._mastery is None:
            self._mastery = kt.compute(self.learner.events)
        return self._mastery

    def unit_states(self) -> dict[str, str]:
        return unit_states(self.catalog, self.mastery())

    def _seen(self) -> set[str]:
        seen = set(self.used)
        if self.learner is not None:
            seen |= self.learner.seen_problem_ids()
        return seen

    def _record(self, event: dict) -> None:
        if self.learner is None:
            return
        try:
            self.learner.record(event)
        except Exception:  # noqa: BLE001 - history must never break practice
            import logging

            logging.getLogger(__name__).exception("could not write practice history")
        self._mastery = None

    def _skills_of(self, problem: dict) -> list[str]:
        if problem.get("id"):
            return list(skill_tree.problem_skills(problem))
        unit_skills = skill_tree.skills_for_practice_unit(str(problem.get("unit") or ""))
        guess = skill_tree.guess_skills(str(problem.get("problem") or ""), unit_skills)
        return guess or [s.id for s in unit_skills]

    def _served(self, problem: dict, unit: Unit, own: bool) -> None:
        """A problem went on the board: close the last one and note it."""
        self._close_open("skipped")
        self.result_owed = True
        self.current = {**problem, "skills": self._skills_of(problem)}
        if own:
            self.current["id"] = None
        event = {
            "kind": "served",
            "problem": problem.get("id") or _own_id(problem["problem"]),
            "unit": unit.id,
            "course": unit.course,
            "skills": self.current["skills"],
            "level": problem.get("level"),
        }
        if own:
            event["text"] = problem["problem"][:MAX_OWN_PROBLEM]
        self._record(event)

    def _close_open(self, outcome: str, hints: dict | None = None) -> dict | None:
        if not self.result_owed or not self.current:
            return None
        self.result_owed = False
        cur = self.current
        event = {
            "kind": "result",
            "problem": cur.get("id") or _own_id(str(cur.get("problem") or "")),
            "unit": cur.get("unit"),
            "course": self.catalog.units[cur["unit"]].course if cur.get("unit") in self.catalog.units else None,
            "skills": cur.get("skills") or [],
            "level": cur.get("level"),
            "outcome": outcome,
            "hints": hints or {},
        }
        self._record(event)
        return event

    def record_result(self, outcome: Any, hints: Any = None) -> tuple[None, dict]:
        """recordPracticeResult: how the problem on the board went."""
        outcome = str(outcome or "").strip().lower()
        if outcome not in kt.OUTCOMES:
            return None, {"ok": False, "error": "outcome must be one of: " + ", ".join(kt.OUTCOMES)}
        if not self.result_owed or not self.current:
            return None, {"ok": True, "note": "Nothing to record: no practice problem is waiting for a result."}
        clean_hints = {}
        if isinstance(hints, dict):
            clean_hints = {k: int(v) for k, v in hints.items()
                           if k in ("pointer", "concept", "example", "breakdown") and isinstance(v, (int, float))}
        event = self._close_open(outcome, clean_hints)
        result: dict = {"ok": True, "recorded": outcome}
        if self.learner is not None and event:
            m = self.mastery()
            states = [m[s].state for s in event["skills"] if s in m]
            if states:
                result["state"] = kt.STATE_LABELS[min(states, key=["working", "getting", "got", "new"].index)]
            result["note"] = "Recorded. Don't mention it; carry on as usual."
        else:
            result["note"] = "Recorded."
        return None, result

    def _course_for_next(self) -> Course | None:
        if self.course is not None:
            return self.course
        if self.course_level is not None:
            found = next((c for c in self.catalog.courses if c.id == self.course_level.course.id), None)
            if found is not None:
                return found
        if self.learner is not None:
            last = self.learner.last_course()
            return next((c for c in self.catalog.courses if c.id == last), None)
        return None

    def _covered_limit(self, course: Course) -> int | None:
        """Highest CED unit covered in class, when setCourseUnit said so."""
        lvl = self.course_level
        if lvl is not None and lvl.course.id == course.id:
            return lvl.unit.number
        return None

    def _recommend(self, course: Course) -> tuple[Unit, dict, str] | None:
        """No unit asked for: the next problem by mastery in this course."""
        seen = self._seen()
        limit = self._covered_limit(course)
        m = self.mastery()
        tree = skill_tree.load_tree()
        by_skill: dict[str, list[dict]] = {}
        units = []
        for u in course.units:
            lvl = curriculum.level_for_practice_unit(u.id)
            if limit is not None and lvl is not None and lvl.unit.number > limit:
                continue
            units.append(u)
            for prob in self.catalog.unit_problems(u):
                if prob["id"] in seen or prob["unit"] != u.id:
                    continue
                for sid in skill_tree.problem_skills(prob, tree):
                    by_skill.setdefault(sid, []).append(prob)
        if not by_skill:
            return None
        cands = [tree.skills[s] for s in tree.skills if s in by_skill]
        best = kt.next_skills(cands, m, tree)[0]
        target = self._start_level(best.id) if self.level is None else self.level
        prob = min(by_skill[best.id], key=lambda q: (abs(q["level"] - target), q["level"]))
        unit = self.catalog.units[prob["unit"]]
        tried = best.id in m and m[best.id].attempts > 0
        why = (f"next topic they haven't tried: {best.title}" if not tried
               else f"a topic they are still working on: {best.title}")
        return unit, prob, why

    def _start_level(self, sid: str) -> int:
        m = self.mastery()
        if sid in m and m[sid].attempts > 0:
            return kt.level_for(m[sid].p)
        return 1

    def problem(
        self,
        unit_query: Any = None,
        *,
        topic: str = "",
        difficulty: str = "same",
        own_problem: str = "",
    ) -> tuple[dict | None, dict]:
        topic = str(topic or "").strip()[:120]
        own = str(own_problem or "").strip()[:MAX_OWN_PROBLEM]
        why = ""
        if not str(unit_query or "").strip():
            course = self._course_for_next()
            if course is None:
                return None, {"ok": False, "error": f"Which course? Ask them, or call {MENU_TOOL_NAME}."}
            rec = self._recommend(course) if not own else None
            if rec is None:
                if own:
                    return None, {"ok": False, "error": "Pass the unit with ownProblem."}
                return None, {"ok": False, "error": f"No stored problems left in {course.name}; pick a unit and write your own."}
            unit, pick, why = rec
            self.course = course
        else:
            unit = self.catalog.unit(unit_query, self.course)
            pick = None
        if unit is None:
            course = self.course
            options = course.units if course is not None else tuple(self.catalog.units.values())
            return None, {
                "ok": False,
                "error": "Unknown unit. Use one of: " + ", ".join(f"{u.id} ({u.title})" for u in options),
            }
        course = next((c for c in self.catalog.courses if c.id == unit.course), None)
        self.course = course
        target = self._target_level(difficulty)
        if own:
            problem = {"id": None, "unit": unit.id, "problem": own, "level": target}
            self.level = target
            self._served(problem, unit, own=True)
            return problem_board(unit, course, own, target), {
                "ok": True,
                "unit": unit.name,
                "problem": own,
                "note": PROBLEM_NOTE,
                **self._ground_unit(unit),
            }
        if pick is None:
            pick, why = self._pick(unit, topic, target, first=self.level is None)
        if pick is None:
            examples = self.catalog.unit_problems(unit)
            done = self.learner.own_problems(unit.id) if self.learner is not None else []
            return None, {
                "ok": True,
                "status": "write_your_own",
                "unit": unit.name,
                "topics": list(unit.topics),
                "message": own_problem_message(unit, examples, topic, done),
                **self._ground_unit(unit),
            }
        self.used.add(pick["id"])
        self.level = pick["level"]
        self._served(pick, unit, own=False)
        result = {
            "ok": True,
            "unit": unit.name,
            "level": LEVEL_NAMES[pick["level"]],
            "problem": pick["problem"],
            "answer": pick["answer"],
            "note": PROBLEM_NOTE + (RESULT_NOTE if self.learner is not None else ""),
            **({"why": why} if why else {}),
            **self._ground_unit(unit),
        }
        if pick.get("bc"):
            result["bcOnly"] = True
        return problem_board(unit, course, pick["problem"], pick["level"]), result

    def _target_level(self, difficulty: str) -> int:
        d = str(difficulty or "same").strip().lower()
        if self.level is None:
            return 1 if d != "harder" else 2
        step = {"easier": -1, "harder": 1}.get(d, 0)
        return max(1, min(3, self.level + step))

    def _pick(self, unit: Unit, topic: str, target: int, *, first: bool = False) -> tuple[dict | None, str]:
        seen = self._seen()
        pool = [p for p in self.catalog.unit_problems(unit) if p["id"] not in seen]
        if topic:
            tw = set(_words(topic))
            scored = [(len(tw & set(_words(p["topic"] + " " + p["problem"]))), p) for p in pool]
            pool = [p for s, p in scored if s > 0]
        if not pool:
            return None, ""
        why = ""
        m = self.mastery()
        if self.learner is not None and not topic and m:
            # Weakest skill first among what is left (mastery.next_skills).
            tree = skill_tree.load_tree()
            by_skill: dict[str, list[dict]] = {}
            for p in pool:
                for sid in skill_tree.problem_skills(p, tree):
                    by_skill.setdefault(sid, []).append(p)
            cands = [tree.skills[s] for s in tree.skills if s in by_skill]
            if cands:
                best = kt.next_skills(cands, m, tree)[0]
                pool = by_skill[best.id]
                if first:
                    target = self._start_level(best.id)
                tried = best.id in m and m[best.id].attempts > 0
                why = (f"a topic they are still working on: {best.title}" if tried and m[best.id].p < kt.GOT_IT
                       else f"next topic in this unit: {best.title}")
        # Closest level to the target, the lower one on a tie; bank order
        # otherwise, so a session runs warm-up first.
        return min(pool, key=lambda p: (abs(p["level"] - target), p["level"])), why

    # ---- taps on the board ----

    def pick_note(self, picked: str, result: dict) -> str:
        """Note for the tutor after a tap on the picker (reply wanted)."""
        note = self._pick_note(picked, result)
        if self.learner is not None and "answer" in result:
            note += f" ({RESULT_NOTE.strip()})"
        if result.get("grounding"):
            note += f" ({result['grounding']})"
        return note

    def _pick_note(self, picked: str, result: dict) -> str:
        if not result.get("ok"):
            return f"(The student tapped {picked} on the board, but it didn't work: {result.get('error')}. Ask them what they'd like to practise.)"
        if result.get("pending") and "answer" in result:
            return (
                f"(Before the session started, the student picked {picked} from "
                "the Courses menu, and this practice problem is on the board now: "
                f"{result['problem']} Answer, only for you to check their work: "
                f"{result['answer']} Read the problem out in a sentence, say they "
                "can work it on paper, then stop and wait. Never say, show or hint "
                "away the answer; no hints until they ask, are stuck, or their page "
                "shows a mistake.)"
            )
        if "problem" in result and "answer" in result:
            return (
                f"(The student tapped {picked} on the board, and this practice "
                f"problem is on the board now: {result['problem']} "
                f"Answer, only for you to check their work: {result['answer']} "
                + PROBLEM_NOTE
                + ")"
            )
        if result.get("opened"):
            return (
                "(The student opened the Courses menu from the top bar; the "
                "course list is on the board. Ask in one short sentence which "
                "course they'd like to practise, then wait.)"
            )
        if result.get("status") == "write_your_own":
            return f"(The student tapped {picked} on the board. {result['message']})"
        if "units" in result:
            names = "; ".join(f"{u['unit']}: {u['name']}" for u in result["units"])
            return (
                f"(The student tapped {picked} on the board; its units are shown "
                f"now: {names}. In one short sentence ask which unit they'd like. "
                "Don't read them all out.)"
            )
        return (
            "(The student went back to the course list on the board. Ask in one "
            "short sentence which course they'd like.)"
        )


def practice_rules(catalog: Catalog | None = None) -> str:
    """System prompt section for practice mode."""
    try:
        catalog = catalog or load_catalog()
    except Exception:  # noqa: BLE001 - the prompt must build regardless
        return ""
    if not catalog.courses:
        return ""
    return (
        "\n\nPractice mode: if the student wants to practise rather than do "
        "homework ('I want to practice', 'give me a problem', 'quiz me'), call "
        f"{MENU_TOOL_NAME}: it puts the courses we have on the board, which "
        f"they can tap or name: {catalog.course_list()}. Practise only from "
        "these, so it matches their class; if they want something else, say "
        "what you have. If they already named a course, pass it to show its "
        f"units; once they name a unit, call {PROBLEM_TOOL_NAME} with it (and "
        "a topic if they said one). If they just want another problem in the "
        f"course they are on, call {PROBLEM_TOOL_NAME} without a unit: it picks "
        "the next topic for this learner from what they have practised (say "
        "the topic in a few words, from 'why' in the result). When they tap "
        "the board, a note tells you what they picked and what is on the "
        "board.\n"
        "While they work a practice problem, every Socratic rule holds just as "
        "for homework. The answer in the result is only for you to check their "
        "work: never say it, put it on the board, or hint so much only copying "
        "is left. Let them work on paper in quiet; check their page when they "
        "ask or say they're done, and use the hint ladder only when they are "
        "stuck or a step is wrong. You may put a hint or similar example on "
        "the board as usual; to bring the problem back afterwards, show it "
        f"again with showOnBoard (call {PROBLEM_TOOL_NAME} only for a new "
        "problem). When they finish and it is right, ask the check-it "
        "question, then offer another: 'harder' if it went smoothly, 'same' "
        "if they needed a lot of help, 'easier' after two hard ones in a row, "
        "or a different unit (show the menu again). Each time a practice "
        f"problem ends, call {RESULT_TOOL_NAME} once, quietly: 'alone' if they "
        "solved it with no hints or only a pointing question, 'hints' if they "
        "needed the rule or a worked example, 'shown_steps' if you had to "
        "break most steps down, 'skipped' if they gave up or moved on. It is "
        "not a board action and you never mention it."
    )
