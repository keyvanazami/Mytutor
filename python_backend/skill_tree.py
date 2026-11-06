"""The skill tree: one skill per College Board topic, with prerequisites.

Nodes come from curriculum/<course>.json (every CED topic, id
"<course>/<code>", e.g. "calc/2.7"). Edges:

- default: a topic needs the topic before it in its unit, and a unit's
  first topic needs the last topic of the unit before (the CED order the
  "covered so far" grounding already assumes). Courses taught in any
  order (CS Principles' Big Ideas) only get the in-unit edges.
- curriculum/skills/<course>.json ``prereqs`` {code: [skill ids or
  codes]} replaces the default for the codes it lists. A bare code means
  the same course; "precalc/2.3" points into another course.

curriculum/skills/problems.json tags each practice-bank problem with the
1-3 skills it practises ({problem id: [skill ids]}). Regenerate or refine
it with scripts/build_skill_tree.py. Problems the tutor writes itself are
tagged by guess_skills() (word overlap with the unit's topic titles).

Knowledge tracing (mastery.py) keeps one number per skill; the board and
parent page roll skills up into units and courses. See docs/LEARNERS.md.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

from . import curriculum

SKILLS_DIR = curriculum.CURRICULUM_DIR / "skills"
PROBLEM_TAGS = SKILLS_DIR / "problems.json"


@dataclass(frozen=True)
class Skill:
    id: str  # "calc/2.7"
    course: str  # "calc"
    unit: int  # CED unit number
    code: str  # "2.7"
    title: str
    bc_only: bool = False


@dataclass
class Tree:
    skills: dict[str, Skill]  # in course order, then CED order
    prereqs: dict[str, tuple[str, ...]]
    problem_tags: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def unit_skills(self, course: str, unit: int) -> list[Skill]:
        return [s for s in self.skills.values() if s.course == course and s.unit == unit]

    def course_skills(self, course: str) -> list[Skill]:
        return [s for s in self.skills.values() if s.course == course]

    def dependents(self, skill_id: str) -> list[str]:
        return [s for s, pre in self.prereqs.items() if skill_id in pre]


def skill_id(course: str, code: str) -> str:
    return f"{course}/{code}"


def _explicit_edges(course: str, directory: Path) -> dict[str, list[str]]:
    try:
        doc = json.loads((directory / f"{course}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out: dict[str, list[str]] = {}
    for code, pre in (doc.get("prereqs") or {}).items():
        out[str(code)] = [p if "/" in str(p) else skill_id(course, str(p)) for p in pre or []]
    return out


def build_tree(
    courses: dict[str, curriculum.Course],
    skills_dir: Path = SKILLS_DIR,
    tags_path: Path | None = None,
) -> Tree:
    skills: dict[str, Skill] = {}
    prereqs: dict[str, tuple[str, ...]] = {}
    for course in courses.values():
        explicit = _explicit_edges(course.id, skills_dir)
        prev_unit_last: str | None = None
        for unit in course.units:
            prev: str | None = None if course.any_order else prev_unit_last
            for topic in unit.topics:
                sid = skill_id(course.id, topic.code)
                skills[sid] = Skill(sid, course.id, unit.number, topic.code, topic.title,
                                    topic.bc_only or unit.bc_only)
                if topic.code in explicit:
                    prereqs[sid] = tuple(explicit[topic.code])
                else:
                    prereqs[sid] = (prev,) if prev else ()
                prev = sid
            if unit.topics and not unit.bc_only:
                prev_unit_last = prev
    tags: dict[str, tuple[str, ...]] = {}
    path = tags_path if tags_path is not None else skills_dir / "problems.json"
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        tags = {str(k): tuple(str(s) for s in v) for k, v in (raw.get("problems") or {}).items()}
    except (OSError, ValueError, AttributeError):
        tags = {}
    return Tree(skills, prereqs, tags)


@lru_cache(maxsize=1)
def load_tree() -> Tree:
    return build_tree(curriculum.load_courses())


def validate(tree: Tree) -> list[str]:
    """Problems with the tree, for the tests: unknown skills, cycles, and
    edges that point forward within a course."""
    errors: list[str] = []
    for sid, pre in tree.prereqs.items():
        me = tree.skills[sid]
        for p in pre:
            other = tree.skills.get(p)
            if other is None:
                errors.append(f"{sid}: unknown prerequisite {p}")
            elif other.course == me.course and (other.unit, _code_key(other.code)) >= (me.unit, _code_key(me.code)):
                errors.append(f"{sid}: prerequisite {p} is not earlier in the course")
    # cycles (cross-course edges could make one)
    state: dict[str, int] = {}

    def visit(node: str, path: list[str]) -> None:
        state[node] = 1
        for p in tree.prereqs.get(node, ()):
            if p not in tree.skills:
                continue
            if state.get(p) == 1:
                errors.append("cycle: " + " -> ".join(path + [p]))
            elif state.get(p) is None:
                visit(p, path + [p])
        state[node] = 2

    for sid in tree.skills:
        if state.get(sid) is None:
            visit(sid, [sid])
    return errors


def _code_key(code: str) -> tuple:
    return tuple(int(x) if x.isdigit() else x for x in re.split(r"[.\-]", code))


# ---- practice units and problems ----


def skills_for_practice_unit(unit_id: str, tree: Tree | None = None) -> list[Skill]:
    """The CED topics of a practice unit ("calc-2", "stats-7": the old
    Stats numbering is mapped through stats.json)."""
    tree = tree or load_tree()
    level = curriculum.level_for_practice_unit(unit_id)
    if level is None:
        return []
    return tree.unit_skills(level.course.id, level.unit.number)


_STOP = frozenset(
    "a an and the of for to in on with by from is are what how why do its it this that as at be or "
    "using use find given into vs between their two one".split()
)


def _words(text: str) -> set[str]:
    out = set()
    for w in re.findall(r"[a-z0-9]+", str(text or "").lower()):
        if w in _STOP or len(w) < 3:
            continue
        for suffix in ("ies", "es", "s"):
            if len(w) > 5 and w.endswith(suffix):
                w = w[: -len(suffix)] + ("y" if suffix == "ies" else "")
                break
        out.add(w)
    return out


def guess_skills(text: str, candidates: Iterable[Skill], *, limit: int = 2, topic: str = "") -> list[str]:
    """Skills whose topic title shares the most words with ``topic``
    (counted twice) and ``text``. Second picks must score at least half
    the first. Empty when nothing overlaps (the caller then uses the
    whole unit)."""
    twords, words = _words(topic), _words(text)
    scored = []
    for i, s in enumerate(candidates):
        title = _words(s.title)
        score = 2 * len(twords & title) + len(words & title)
        if score:
            scored.append((-score, i, s.id))
    scored.sort()
    if not scored:
        return []
    best = -scored[0][0]
    return [sid for score, _i, sid in scored[:limit] if -score * 2 >= best]


def problem_skills(problem: dict, tree: Tree | None = None) -> tuple[str, ...]:
    """The skills a bank problem practises: its tags, else a guess from
    its topic words, else every topic of its unit."""
    tree = tree or load_tree()
    pid = str(problem.get("id") or "")
    if pid and pid in tree.problem_tags:
        return tree.problem_tags[pid]
    unit_skills = skills_for_practice_unit(str(problem.get("unit") or ""), tree)
    guess = guess_skills(str(problem.get("problem") or ""), unit_skills, topic=str(problem.get("topic") or ""))
    return tuple(guess or (s.id for s in unit_skills))


def tree_json(course: str, tree: Tree | None = None) -> dict[str, Any]:
    """One course's tree for GET /api/skills/{course}."""
    tree = tree or load_tree()
    skills = tree.course_skills(course)
    return {
        "course": course,
        "skills": [
            {"id": s.id, "unit": s.unit, "code": s.code, "title": s.title, "prereqs": list(tree.prereqs.get(s.id, ())),
             **({"bcOnly": True} if s.bc_only else {})}
            for s in skills
        ],
    }
