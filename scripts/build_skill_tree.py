"""Build the skill tree's data files (python_backend/skill_tree.py).

    python scripts/build_skill_tree.py tags            # curriculum/skills/problems.json
    python scripts/build_skill_tree.py check           # print tree problems, exit 1 if any
    python scripts/build_skill_tree.py edges COURSE    # ask Gemini for prerequisites (needs GEMINI_API_KEY)

tags: every practice-bank problem gets 1-3 CED topic codes. OVERRIDES
below were picked by hand (reviewing the word-overlap guess for each
problem); the rest keep the guess. Add a problem to the bank, run this,
and check its line in the output; put a better pick in OVERRIDES.

edges: writes curriculum/skills/<course>.json with each topic's real
prerequisites (0-3, earlier in the course or in a course it assumes).
Review the file before committing it; nothing calls a model at runtime.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from python_backend import curriculum, skill_tree  # noqa: E402
from python_backend.practice_problems import PROBLEMS  # noqa: E402

# problem id: CED topic codes in the problem's course (hand-picked).
OVERRIDES = {
 "pc1-avg-rate": ["1.2"], "pc1-transformations": ["1.12"], "pc2-inverse": ["2.8"], "pc2-log-equation": ["2.13"],
 "pc2-growth-model": ["2.5", "2.6"], "pc3-sinusoid": ["3.5", "3.6"], "pc3-pythagorean": ["3.12"],
 "c1-limit-factor": ["1.6"], "c2-power-rule": ["2.5"], "c2-quotient-rule": ["2.9"], "c2-limit-definition": ["2.2"],
 "c3-inverse-trig": ["3.4"], "c3-inverse-derivative": ["3.3"], "c6-ftc": ["6.7"], "c6-riemann": ["6.2"],
 "c6-antiderivative": ["6.8"], "c7-cooling": ["7.8"],
 "s1-five-number": ["1.7", "1.8"], "s1-z-scores": ["1.7"], "s1-empirical-rule": ["2.11"], "s1-mean-median": ["1.6", "1.7"],
 "s2-two-way": ["2.1", "2.2"], "s3-bias": ["1.12"], "s3-sampling-method": ["1.11"], "s3-experiment": ["1.13"],
 "s3-causation": ["1.13"], "s4-geometric": ["2.8", "2.9"], "s4-tree": ["2.6"], "s5-sample-mean": ["2.12"],
 "s5-sample-proportion": ["2.12", "3.2"], "s6-interpret-ci": ["3.4"], "s8-gof": ["3.14", "3.15"],
 "s8-expected-count": ["3.14"], "s9-slope-test": ["5.5"], "s9-slope-interval": ["5.5"], "s9-conditions": ["5.3", "5.4"],
 "bio1-dehydration-count": ["1.3"], "bio1-dna-complement": ["1.6"], "bio2-sa-v-ratio": ["2.2"],
 "bio2-water-potential": ["2.7"], "bio3-inhibitor": ["3.2"], "bio5-dihybrid": ["5.3"], "bio5-sex-linked": ["5.4"],
 "bio5-chi-square": ["5.3"], "bio5-meiosis": ["5.2"], "bio8-keystone": ["8.5", "8.7"],
 "chem2-lewis-hcn": ["2.5", "2.6"], "chem5-first-order-half-life": ["5.3"],
 "csa1-aliasing": ["1.12", "1.13"], "csa1-math-random-range": ["1.11"], "csa2-nested-loop-count": ["2.11"],
 "csa2-if-else-if-order": ["2.3", "2.4"], "csa2-short-circuit": ["2.5"], "csa2-write-count-char": ["2.10"],
 "csa3-static-ids": ["3.7"], "csa3-write-class": ["3.4", "3.5"], "csa4-write-array-max": ["4.4", "4.5"],
 "csa4-arraylist-remove-trace": ["4.9", "4.10"], "csa4-2d-column-sum": ["4.12"], "csa4-binary-search-trace": ["4.14"],
 "csa4-selection-sort-passes": ["4.15"],
 "csp1-test-boundaries": ["1.4"], "csp3-repeat-trace": ["3.8"], "csp3-write-count-above": ["3.10", "3.13"],
 "csp5-public-key": ["5.6"], "csp5-safe-computing": ["5.6"],
 "apes1-ten-percent": ["1.10"], "apes3-rule-of-70": ["3.8"], "apes3-survivorship": ["3.2", "3.3"], "p2-15-hydrogen-levels": ["15.2", "15.3"], "apes3-growth-rate": ["3.8"],
 "apes3-percent-change": ["3.8"], "apes4-soil-texture": ["4.3"], "apes4-hadley-deserts": ["4.5", "4.8"],
 "apes4-el-nino": ["4.9"], "apes5-tragedy-commons": ["5.1", "5.8"], "apes5-irrigation-water": ["5.5"],
 "apes5-aquifer": ["5.5"], "apes6-power-plant-efficiency": ["6.5"], "apes6-kwh-cost": ["6.13"],
 "apes6-renewable-tradeoffs": ["6.8", "6.9", "6.12"], "apes7-scrubber": ["7.6"], "apes8-landfill": ["8.9"],
 "apes9-co2-percent": ["9.4"], "apes9-ocean-acidification": ["9.7"],
 "hugeo-1-mercator": ["1.1"], "hugeo-1-scale-of-analysis": ["1.6"], "hugeo-2-pyramid": ["2.4", "2.9"],
 "hugeo-2-push-pull": ["2.10"], "hugeo-3-relocation-expansion": ["3.4"], "hugeo-3-hierarchical-stimulus": ["3.4"],
 "hugeo-4-gerrymandering": ["4.6"], "hugeo-4-boundary-types": ["4.4"], "hugeo-6-rank-size": ["6.4"],
 "hugeo-6-bid-rent-burgess": ["6.5", "6.6"], "hugeo-7-weber": ["7.5"],
 "macro-2-cpi-inflation": ["2.4"], "macro-2-real-gdp": ["2.6", "2.7"], "macro-5-phillips": ["5.2"],
 "macro-5-crowding-out": ["5.5"], "macro-6-forex": ["6.5"], "macro-6-policy-chain": ["6.4", "6.6"],
 "micro-1-ppc-opportunity-cost": ["1.3"], "micro-1-marginal-analysis": ["1.5", "1.6"], "micro-2-shift-both": ["2.7"],
 "micro-2-price-ceiling": ["2.8"], "micro-2-tax-incidence": ["2.8"], "micro-2-elasticity-revenue": ["2.3"],
 "micro-3-cost-table": ["3.2"], "micro-3-pc-profit": ["3.5", "3.7"], "micro-3-shutdown": ["3.6"],
 "micro-4-monopoly": ["4.2"], "micro-5-monopsony": ["5.4"], "micro-6-negative-externality": ["6.2", "6.4"],
 "micro-6-lorenz-gini": ["6.5"],
 "phys1-1-vt-graph": ["1.3"], "phys1-1-free-fall": ["1.2"], "phys1-1-projectile-cliff": ["1.5"],
 "phys1-2-net-force": ["2.2", "2.5"], "phys1-2-incline": ["2.5", "2.7"], "phys1-2-atwood": ["2.5"],
 "phys1-2-circular": ["2.9"], "phys1-3-energy-ramp": ["3.4"], "phys1-3-work-friction": ["3.2"],
 "phys1-4-recoil": ["4.3"], "phys1-5-seesaw": ["5.5"], "phys1-5-pulley-alpha": ["5.6"],
 "phys1-6-skater": ["6.4"], "phys1-7-shm-energy": ["7.4"], "phys1-7-pendulum": ["7.2"],
 "phys1-8-buoyancy": ["8.3"], "phys1-8-bernoulli": ["8.4"],
 "p2-9-first-law": ["9.4"], "p2-9-pv-cycle": ["9.4"], "p2-10-coulomb": ["10.1"], "p2-10-field-potential": ["10.3", "10.5"],
 "p2-11-series-parallel": ["11.5"], "p2-11-rc-charging": ["11.8"], "p2-12-charge-in-field": ["12.2"],
 "p2-12-faraday-coil": ["12.4"], "p2-14-standing-string": ["14.6"], "p2-15-half-life": ["15.8"],
 "pcem8-flux": ["8.5"], "pcem8-rod-axis": ["8.4"], "pcem9-potential-two-charges": ["9.2"],
 "pcem9-field-from-potential": ["9.2"], "pcem9-energy-conservation": ["9.3"], "pcem10-dielectric-battery": ["10.4"],
 "pcem11-power": ["11.4"], "pcem11-rc-charging": ["11.8"], "pcem11-kirchhoff-two-batteries": ["11.6", "11.7"],
 "pcem12-proton-circle": ["12.1", "12.2"], "pcem12-ampere-thick-wire": ["12.4"],
 "pcem13-faraday-coil": ["13.2"], "pcem13-sliding-rod": ["13.2", "13.3"], "pcem13-lr-circuit": ["13.5"],
 "pcem13-flux-calculus": ["13.1", "13.2"],
 "pcm-2-drag-terminal": ["2.9"], "pcm-2-variable-force": ["2.5"], "pcm-3-force-from-potential": ["3.3"],
 "pcm-4-center-of-mass-rod": ["4.1"], "pcm-5-rod-inertia": ["5.4"], "pcm-5-falling-rod": ["5.3", "5.6"],
 "pcm-6-variable-torque": ["6.3"], "pcm-7-shm-differential": ["7.1"], "pcm-7-physical-pendulum": ["7.5"],
 "psych-1-ssri-reuptake": ["1.3"], "psych-2-memory-stages": ["2.3", "2.4"], "psych-2-serial-position": ["2.6"],
 "psych-2-heuristics": ["2.2"], "psych-3-classical-labels": ["3.7"], "psych-3-reinforcement-schedules": ["3.8"],
 "psych-3-experiment-design": ["3.1"], "psych-4-bystander": ["4.3"], "psych-5-gas": ["5.1"],
 "psych-5-diathesis-stress": ["5.3"],
 "gov-1-checks-balances": ["1.6"], "gov-1-federalism-powers": ["1.7", "1.8"], "gov-2-bill-to-law": ["2.2"],
 "gov-2-judicial-review-scenario": ["2.8", "2.11"], "gov-3-gideon": ["3.9"], "gov-4-socialization": ["4.2"],
 "gov-5-electoral-college": ["5.8"], "gov-5-linkage": ["5.3", "5.6", "5.12"],
}

COURSE_ASSUMES = {
    "calc": ["precalc"], "physics-2": ["physics-1"], "physics-c-mech": ["calc"],
    "physics-c-em": ["physics-c-mech", "calc"], "macroeconomics": ["microeconomics"],
}


def build_tags() -> dict[str, list[str]]:
    tree = skill_tree.build_tree(curriculum.load_courses(), tags_path=Path("/nonexistent"))
    out: dict[str, list[str]] = {}
    for p in PROBLEMS:
        level = curriculum.level_for_practice_unit(p["unit"])
        if level is None:
            continue
        course = level.course.id
        if p["id"] in OVERRIDES:
            out[p["id"]] = [skill_tree.skill_id(course, c) for c in OVERRIDES[p["id"]]]
            continue
        cands = skill_tree.skills_for_practice_unit(p["unit"], tree)
        guess = skill_tree.guess_skills(p["problem"], cands, topic=p["topic"])
        out[p["id"]] = guess or [s.id for s in cands[:1]]
    return out


def cmd_tags() -> int:
    tags = build_tags()
    tree = skill_tree.load_tree()
    path = skill_tree.SKILLS_DIR / "problems.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {"about": "Practice-bank problem id -> CED skills it practises. Built by scripts/build_skill_tree.py tags.",
           "problems": tags}
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for pid, sids in tags.items():
        print(pid, "->", "; ".join(f"{s} {tree.skills[s].title}" if s in tree.skills else f"{s} ??" for s in sids))
    print(f"wrote {path} ({len(tags)} problems)")
    return 0


def cmd_check() -> int:
    skill_tree.load_tree.cache_clear()
    errors = skill_tree.validate(skill_tree.load_tree())
    for e in errors:
        print(e)
    print(f"{len(errors)} problems")
    return 1 if errors else 0


EDGE_PROMPT = """You are mapping prerequisites between topics of {name} (College Board CED).
For each topic below, list its direct prerequisites: 0 to 3 topics a student must
already know to learn it. Only earlier topics of this course, or topics of these
courses it builds on: {assumes}. Prefer the most direct ones; skip a topic that is only
needed through another listed prerequisite. Return ONLY JSON:
{{"prereqs": {{"<code>": ["<code>" or "<course>/<code>", ...], ...}}}}

Topics of {name}:
{topics}
{other}"""


def cmd_edges(course_id: str) -> int:
    from google import genai  # only needed here

    courses = curriculum.load_courses()
    course = courses[course_id]
    lines = [f"{t.code} {t.title} (unit {u.number}: {u.title})" for u in course.units for t in u.topics]
    other = ""
    for oid in COURSE_ASSUMES.get(course_id, []):
        oc = courses[oid]
        other += f"\nTopics of {oc.name} (refer to them as {oid}/<code>):\n" + "\n".join(
            f"{oid}/{t.code} {t.title}" for u in oc.units for t in u.topics)
    prompt = EDGE_PROMPT.format(name=course.name, assumes=", ".join(COURSE_ASSUMES.get(course_id, [])) or "none",
                                topics="\n".join(lines), other=other)
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    resp = client.models.generate_content(model=os.environ.get("GEMINI_SKILL_MODEL", "gemini-pro-latest"), contents=prompt)
    text = resp.text.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    doc = json.loads(text)
    path = skill_tree.SKILLS_DIR / f"{course_id}.json"
    path.write_text(json.dumps({"course": course_id, "about": "Prerequisites per CED topic code (scripts/build_skill_tree.py edges). Reviewed by hand.",
                                "prereqs": doc.get("prereqs") or {}}, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    return cmd_check()


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["tags"]:
        sys.exit(cmd_tags())
    if args[:1] == ["check"]:
        sys.exit(cmd_check())
    if args[:1] == ["edges"] and len(args) == 2:
        sys.exit(cmd_edges(args[1]))
    print(__doc__)
    sys.exit(2)
