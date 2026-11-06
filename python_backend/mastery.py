"""Knowledge tracing: how likely a learner is to know each skill.

Classic Bayesian Knowledge Tracing (BKT) per skill (skill_tree.py: one
skill per College Board topic), replayed over the learner's history
(learners.py) whenever it is needed. One parameter set for every skill:

    PRIOR  chance a skill is known before any evidence
    LEARN  chance an attempt teaches it
    SLIP   chance a student who knows it still gets it wrong
    GUESS  chance a student who doesn't know it gets it right anyway
           (lower for exam-style problems, which are hard to guess)

The tutor never hands out answers, so "right" means how much help it
took (OUTCOMES): alone counts as right, after concept/example hints as
half right, needing the breakdown rung as wrong, skipped as wrong at
half weight. Homework problems from the parent report count at half
weight. A weighted observation moves the estimate part of the way.

A "got it" on a skill nudges its direct prerequisites up a little
(PREREQ_WEIGHT), since you can rarely do the later one without them.

States: "new" (no evidence), "working" (< WORKING), "getting" (<
GOT_IT), "got" (>= GOT_IT). The board shows units as dots, the parent
page shows each topic; the tutor gets a short note (tutor_note) and the
practice picker uses next_skill(). See docs/LEARNERS.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

from . import skill_tree

PRIOR = 0.15
LEARN = 0.15
SLIP = 0.10
GUESS = 0.20
GUESS_HARD = 0.10  # level 3 (exam style)

WORKING = 0.4
GOT_IT = 0.85
PREREQ_WEIGHT = 0.25

# outcome: (fraction right, weight)
OUTCOMES: dict[str, tuple[float, float]] = {
    "alone": (1.0, 1.0),
    "hints": (0.5, 1.0),
    "shown_steps": (0.0, 1.0),
    "skipped": (0.0, 0.5),
}
HOMEWORK_WEIGHT = 0.5
STATE_LABELS = {"new": "not started", "working": "working on it", "getting": "getting there", "got": "got it"}


@dataclass
class SkillState:
    p: float = PRIOR
    attempts: int = 0
    last: str = ""
    outcomes: list[str] = field(default_factory=list)  # most recent last, capped

    @property
    def state(self) -> str:
        return state_of(self.p, self.attempts)


def state_of(p: float, attempts: int) -> str:
    if attempts <= 0:
        return "new"
    if p >= GOT_IT:
        return "got"
    if p >= WORKING:
        return "getting"
    return "working"


def bkt_update(p: float, right: float, weight: float = 1.0, *, level: int | None = None) -> float:
    """One observation: ``right`` is 0..1 (0.5 = half right), ``weight``
    0..1 how much it counts."""
    guess = GUESS_HARD if level == 3 else GUESS
    p_right = p * (1 - SLIP) / (p * (1 - SLIP) + (1 - p) * guess)
    p_wrong = p * SLIP / (p * SLIP + (1 - p) * (1 - guess))
    post = right * p_right + (1 - right) * p_wrong
    after = post + (1 - post) * LEARN
    return min(0.999, max(0.001, p + weight * (after - p)))


def observation(event: dict[str, Any]) -> tuple[float, float] | None:
    """(fraction right, weight) for a result or homework event."""
    if event.get("kind") not in ("result", "homework"):
        return None
    base = OUTCOMES.get(str(event.get("outcome") or ""))
    if base is None:
        return None
    right, weight = base
    if event.get("kind") == "homework":
        weight *= HOMEWORK_WEIGHT
    if isinstance(event.get("weight"), (int, float)):
        weight = float(event["weight"])
    return right, max(0.0, min(1.0, weight))


def compute(events: Iterable[dict[str, Any]], tree: skill_tree.Tree | None = None) -> dict[str, SkillState]:
    tree = tree or skill_tree.load_tree()
    skills: dict[str, SkillState] = {}
    for event in events:
        obs = observation(event)
        if obs is None:
            continue
        right, weight = obs
        level = event.get("level") if isinstance(event.get("level"), int) else None
        for sid in event.get("skills") or []:
            sid = str(sid)
            if sid not in tree.skills:
                continue
            st = skills.setdefault(sid, SkillState())
            was_got = st.p >= GOT_IT and st.attempts > 0
            st.p = bkt_update(st.p, right, weight, level=level)
            st.attempts += 1
            st.last = str(event.get("t") or "")
            st.outcomes = (st.outcomes + [str(event.get("outcome"))])[-5:]
            if not was_got and st.p >= GOT_IT and right >= 1.0:
                for pre in tree.prereqs.get(sid, ()):
                    if pre in tree.skills:
                        ps = skills.setdefault(pre, SkillState())
                        ps.p = bkt_update(ps.p, 1.0, PREREQ_WEIGHT)
                        # nudged, not tried: stays "new" in the counts
    return skills


def p_of(mastery: dict[str, SkillState], sid: str) -> float:
    st = mastery.get(sid)
    return st.p if st is not None else PRIOR


def unit_rollup(mastery: dict[str, SkillState], skills: list[skill_tree.Skill]) -> dict[str, Any]:
    """A unit's state for the board's dots and the parent page: the mean
    estimate over its topics that have evidence, and how many are got."""
    tried = [mastery[s.id] for s in skills if s.id in mastery and mastery[s.id].attempts > 0]
    if not tried:
        return {"state": "new", "p": None, "tried": 0, "got": 0, "topics": len(skills)}
    mean = sum(t.p for t in tried) / len(tried)
    got = sum(1 for t in tried if t.p >= GOT_IT)
    # A unit is "got" only when most of its topics are.
    state = state_of(mean, len(tried))
    if state == "got" and got < max(1, (len(skills) + 1) // 2):
        state = "getting"
    return {"state": state, "p": round(mean, 3), "tried": len(tried), "got": got, "topics": len(skills)}


def course_mastery(course: str, mastery: dict[str, SkillState], tree: skill_tree.Tree | None = None) -> dict[str, Any]:
    """Every unit and topic of a course, for GET /api/learners/{id}/mastery."""
    tree = tree or skill_tree.load_tree()
    units: dict[int, list[skill_tree.Skill]] = {}
    for s in tree.course_skills(course):
        units.setdefault(s.unit, []).append(s)
    from . import curriculum

    cdef = curriculum.load_courses().get(course)
    out = []
    for number, skills in units.items():
        unit = cdef.unit(number) if cdef else None
        out.append({
            "number": number,
            "title": unit.title if unit else "",
            **unit_rollup(mastery, skills),
            "skills": [
                {"id": s.id, "code": s.code, "title": s.title,
                 "p": round(mastery[s.id].p, 3) if s.id in mastery else None,
                 "attempts": mastery[s.id].attempts if s.id in mastery else 0,
                 "state": mastery[s.id].state if s.id in mastery else "new",
                 "outcomes": mastery[s.id].outcomes if s.id in mastery else [],
                 "prereqs": list(tree.prereqs.get(s.id, ()))}
                for s in skills
            ],
        })
    return {"course": course, "name": cdef.name if cdef else course, "units": out}


def next_skills(
    candidates: list[skill_tree.Skill],
    mastery: dict[str, SkillState],
    tree: skill_tree.Tree | None = None,
) -> list[skill_tree.Skill]:
    """Candidates in the order to practise them: skills not yet got whose
    prerequisites are at least "getting there" (or untried, at the start
    of a course) first, weakest first, CED order on a tie; got skills last."""
    tree = tree or skill_tree.load_tree()
    order = {s.id: i for i, s in enumerate(candidates)}

    def ready(s: skill_tree.Skill) -> bool:
        for pre in tree.prereqs.get(s.id, ()):
            st = mastery.get(pre)
            if st is not None and st.attempts > 0 and st.p < WORKING:
                return False
        return True

    def key(s: skill_tree.Skill) -> tuple:
        p = p_of(mastery, s.id)
        got = p >= GOT_IT and s.id in mastery and mastery[s.id].attempts > 0
        return (got, not ready(s), p if s.id in mastery else PRIOR, order[s.id])

    return sorted(candidates, key=key)


def level_for(p: float) -> int:
    """Starting problem level for a skill estimate."""
    if p < WORKING:
        return 1
    if p < 0.7:
        return 2
    return 3


def weakest_prereq(sid: str, mastery: dict[str, SkillState], tree: skill_tree.Tree | None = None) -> str | None:
    tree = tree or skill_tree.load_tree()
    pres = [p for p in tree.prereqs.get(sid, ()) if p in tree.skills]
    tried = [p for p in pres if p in mastery and mastery[p].attempts > 0]
    if not tried:
        return None
    weakest = min(tried, key=lambda p: mastery[p].p)
    return weakest if mastery[weakest].p < GOT_IT else None


def tutor_note(
    name: str,
    events: list[dict[str, Any]],
    mastery: dict[str, SkillState],
    tree: skill_tree.Tree | None = None,
) -> str:
    """The learner section of the system prompt: who this is and what
    they have practised. Under ~120 words; empty for a new learner."""
    tree = tree or skill_tree.load_tree()
    first = (name or "").strip().split(" ")[0]
    if first.lower() == "student":  # the placeholder learners.ensure_default makes
        first = ""
    head = f"\n\nThe learner: {first}." if first else "\n\nThe learner:"
    tried = [(sid, st) for sid, st in mastery.items() if st.attempts > 0 and sid in tree.skills]
    if not tried:
        return (head + " No practice history yet. Use their name now and then, naturally."
                if first else "")
    last_course = next((str(e["course"]) for e in reversed(events) if e.get("course")), "")
    from . import curriculum

    courses = curriculum.load_courses()
    recent = sorted(tried, key=lambda kv: kv[1].last, reverse=True)
    got = [tree.skills[s].title for s, st in recent if st.p >= GOT_IT][:3]
    working = [tree.skills[s].title for s, st in recent if st.p < WORKING][:3]
    parts = [head]
    if last_course in courses:
        unit = next((tree.skills[s].unit for s, _st in recent if tree.skills[s].course == last_course), None)
        parts.append(f" Last practised {courses[last_course].name}" + (f", unit {unit}." if unit else "."))
    if got:
        parts.append(" Has got: " + "; ".join(got) + ".")
    if working:
        parts.append(" Still working on: " + "; ".join(working) + ".")
    parts.append(
        " Use this quietly: lean on what they've got, and on the topics they are "
        "still working on start one rung lower on the hint ladder and check each "
        "step. You may suggest practising one of those, never insist. Never "
        "mention scores, levels or this note to them."
    )
    return "".join(parts)


def profile_summary(events: list[dict[str, Any]], tree: skill_tree.Tree | None = None) -> dict[str, Any]:
    """A learner at a glance, for the parent page's profile view: totals,
    how independently they work, and day by day how many topics they had
    got (mastery replayed up to the end of each day)."""
    tree = tree or skill_tree.load_tree()
    results = [e for e in events if e.get("kind") in ("result", "homework") and observation(e) is not None]
    outcomes = {k: 0 for k in OUTCOMES}
    for e in results:
        outcomes[str(e.get("outcome"))] += 1
    practice = [e for e in results if e.get("kind") == "result"]
    finished = [e for e in practice if e.get("outcome") != "skipped"]
    days: list[str] = []
    by_day: dict[str, list[dict[str, Any]]] = {}
    for e in results:
        day = str(e.get("t") or "")[:10]
        if not day:
            continue
        if day not in by_day:
            days.append(day)
        by_day.setdefault(day, []).append(e)
    timeline = []
    seen: list[dict[str, Any]] = []
    for day in sorted(days):
        seen += by_day[day]
        m = compute(seen, tree)
        tried = [st for st in m.values() if st.attempts > 0]
        todays = [e for e in by_day[day] if e.get("kind") == "result"]
        alone = sum(1 for e in todays if e.get("outcome") == "alone")
        timeline.append({
            "date": day,
            "problems": len(todays),
            "alone": alone,
            "got": sum(1 for st in tried if st.p >= GOT_IT),
            "tried": len(tried),
        })
    m = compute(events, tree)
    tried = {sid: st for sid, st in m.items() if st.attempts > 0}
    courses: dict[str, dict[str, int]] = {}
    for sid, st in tried.items():
        c = courses.setdefault(tree.skills[sid].course, {"tried": 0, "got": 0, "topics": len(tree.course_skills(tree.skills[sid].course))})
        c["tried"] += 1
        c["got"] += st.p >= GOT_IT
    return {
        "problems": len(practice),
        "homework": len(results) - len(practice),
        "outcomes": outcomes,
        "independence": round(100 * sum(e.get("outcome") == "alone" for e in finished) / len(finished)) if finished else None,
        "days_active": len(days),
        "first": min(days) if days else None,
        "last": max(days) if days else None,
        "topics": {
            "tried": len(tried),
            "got": sum(1 for st in tried.values() if st.p >= GOT_IT),
            "getting": sum(1 for st in tried.values() if WORKING <= st.p < GOT_IT),
            "working": sum(1 for st in tried.values() if st.p < WORKING),
        },
        "courses": courses,
        "timeline": timeline[-90:],
    }
