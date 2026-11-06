"""AP course structure (curriculum/*.json, python_backend/curriculum.py),
the covered-so-far grounding the tutor gets, and the CED parser in
scripts/fetch_curriculum.py."""
from __future__ import annotations

import asyncio
import importlib.util
import json
import re
import unittest
from pathlib import Path

from python_backend import curriculum
from python_backend.curriculum import (
    GROUNDING_RULES,
    TOOL_NAME,
    covered_units,
    find_course,
    grounding_note,
    level_for_practice_unit,
    load_courses,
    resolve,
)
from python_backend.practice import PROBLEM_TOOL_NAME, PracticeSession, load_catalog
from python_backend.tutor_mode import build_tutor_system_instruction, build_tutor_tool_declarations
from python_backend.tutor_session import TutorSession

ROOT = Path(__file__).resolve().parents[2]
CURRICULUM = ROOT / "curriculum"

# Course ids the animation library (scene META course_ids) joins on.
EXPECTED_IDS = {
    "precalc", "calc", "stats", "physics-1", "physics-2", "physics-c-mech", "physics-c-em",
    "chemistry", "biology", "environmental-science", "computer-science-a",
    "computer-science-principles", "macroeconomics", "microeconomics", "psychology",
    "human-geography", "us-government", "music-theory",
}


def _load_fetch_script():
    spec = importlib.util.spec_from_file_location("fetch_curriculum", ROOT / "scripts" / "fetch_curriculum.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class DataTest(unittest.TestCase):
    def setUp(self):
        self.courses = load_courses()

    def test_every_expected_course_is_there(self):
        self.assertEqual(set(self.courses), EXPECTED_IDS)

    def test_index_matches_the_course_files(self):
        index = json.loads((CURRICULUM / "index.json").read_text(encoding="utf-8"))
        self.assertEqual({c["id"] for c in index["courses"]}, EXPECTED_IDS)
        for entry in index["courses"]:
            course = self.courses[entry["id"]]
            self.assertEqual(entry["units"], len(course.units), entry["id"])
            self.assertEqual(entry["topics"], sum(len(u.topics) for u in course.units), entry["id"])

    def test_units_and_topic_codes_are_in_order(self):
        for course in self.courses.values():
            numbers = [u.number for u in course.units]
            self.assertEqual(numbers, sorted(numbers), course.id)
            self.assertEqual(numbers, list(range(numbers[0], numbers[0] + len(numbers))), course.id)
            for u in course.units:
                self.assertTrue(u.topics, f"{course.id} unit {u.number} has no topics")
                minors = []
                for t in u.topics:
                    major, minor = t.code.split(".")
                    self.assertEqual(int(major), u.number, f"{course.id} {t.code}")
                    minors.append(int(minor))
                    self.assertTrue(t.title and t.title == t.title.strip(), f"{course.id} {t.code}")
                self.assertEqual(minors, list(range(1, len(minors) + 1)), f"{course.id} unit {u.number}")

    def test_sources_point_at_college_board(self):
        for course in self.courses.values():
            for key in ("ced_pdf", "course_page"):
                self.assertRegex(course.sources.get(key, ""), r"^https://apcentral\.collegeboard\.org/", course.id)
            self.assertTrue(course.ced.startswith("Effective Fall"), course.id)
            self.assertTrue(course.assumes, course.id)

    def test_files_hold_only_structure(self):
        allowed_course = {"id", "name", "ced", "sources", "fetched", "aliases", "assumes", "units",
                          "unit_word", "any_order", "legacy_units"}
        for path in CURRICULUM.glob("*.json"):
            if path.name == "index.json":
                continue
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertLessEqual(set(doc), allowed_course, path.name)
            for u in doc["units"]:
                self.assertLessEqual(set(u), {"number", "title", "topics", "bc_only", "assessed"}, path.name)
                for t in u["topics"]:
                    self.assertLessEqual(set(t), {"code", "title", "bc_only", "unverified"}, path.name)

    def test_calculus_bc_only_parts(self):
        calc = self.courses["calc"]
        self.assertTrue(calc.unit(9).bc_only and calc.unit(10).bc_only)
        self.assertFalse(calc.unit(6).bc_only)
        bc_topics = {t.code for u in calc.units for t in u.topics if t.bc_only}
        self.assertEqual(bc_topics, {"6.11", "6.12", "6.13", "7.5", "7.9", "8.13"})

    def test_stats_legacy_units_map_onto_the_current_ced(self):
        stats = self.courses["stats"]
        legacy = stats.legacy_units["map"]
        self.assertEqual(sorted(int(k) for k in legacy), list(range(1, 10)))
        for entry in legacy.values():
            self.assertIsNotNone(stats.unit(entry["unit"]))

    def test_animation_library_topic_codes_exist(self):
        # Precalc and Calc scenes cite CED codes ("P 1.4" for precalc).
        # Stats scenes still use the 2020 numbering, so they are skipped.
        index = json.loads((ROOT / "animation_library" / "index.json").read_text(encoding="utf-8"))
        codes = {cid: {t.code for u in c.units for t in u.topics} for cid, c in self.courses.items()}
        checked = 0
        for entry in index["animations"]:
            unit = str(entry.get("unit") or "")
            for code in entry.get("ced_topics") or []:
                if code.startswith("P "):
                    self.assertIn(code[2:], codes["precalc"], entry["id"])
                elif unit.startswith(("Calc", "Precalc")):
                    self.assertIn(code, codes["calc"], f"{entry['id']} {code}")
                else:
                    continue
                checked += 1
        self.assertGreater(checked, 50)


class FindTest(unittest.TestCase):
    def test_course_names(self):
        cases = {
            "AP Precalculus": "precalc", "pre-calc": "precalc", "AP Calculus AB": "calc",
            "calculus bc": "calc", "AP Physics 1": "physics-1", "AP Physics C: E&M": "physics-c-em",
            "Physics C Mechanics": "physics-c-mech", "AP Chem": "chemistry", "AP Stats": "stats",
            "APES": "environmental-science", "AP CSA": "computer-science-a", "US Gov": "us-government",
            "AP Psychology": "psychology", "AP Human Geography": "human-geography",
        }
        for query, cid in cases.items():
            course, _ab = find_course(query)
            self.assertIsNotNone(course, query)
            self.assertEqual(course.id, cid, query)
        self.assertEqual(find_course("AP Calculus AB"), (load_courses()["calc"], True))
        self.assertFalse(find_course("AP Calculus BC")[1])
        self.assertEqual(find_course("underwater basket weaving"), (None, False))

    def test_units_by_number_or_name(self):
        self.assertEqual(resolve("AP Chemistry", "unit 5").unit.title, "Kinetics")
        self.assertEqual(resolve("AP Chemistry", "Kinetics").unit.number, 5)
        self.assertEqual(resolve("AP Precalculus", "Exponential and Logarithmic Functions").unit.number, 2)
        self.assertIsNone(resolve("AP Precalculus", "9"))
        # A BC unit asked for under AB is BC.
        self.assertFalse(resolve("AP Calculus AB", "10").ab)

    def test_practice_unit_ids(self):
        self.assertEqual(level_for_practice_unit("precalc-2").unit.number, 2)
        self.assertEqual(level_for_practice_unit("calc-7").unit.title, "Differential Equations")
        # 2020 Stats unit 7 (means) is unit 4 of the 2026 CED.
        self.assertEqual(level_for_practice_unit("stats-7").unit.number, 4)
        self.assertIsNone(level_for_practice_unit("nonsense"))
        for uid in load_catalog().units:
            self.assertIsNotNone(level_for_practice_unit(uid), uid)


class GroundingTest(unittest.TestCase):
    def test_precalc_unit_1_has_no_later_methods(self):
        note = grounding_note(resolve("AP Precalculus", "1"))
        covered, _, later = note.partition("Not covered yet")
        self.assertIn("1.12 Transformations of Functions", covered)
        self.assertNotIn("2.11 Logarithmic Functions", covered)
        self.assertIn("Exponential and Logarithmic Functions", later)
        self.assertIn("No calculus", note)
        self.assertIn("Don't use a method", note)

    def test_earlier_units_count_as_covered(self):
        level = resolve("AP Calculus BC", "3")
        units = [u.number for u, _ in covered_units(level)]
        self.assertEqual(units, [1, 2, 3])
        note = grounding_note(level)
        covered = note.split("Not covered yet")[0]
        self.assertIn("2.8 The Product Rule", covered)
        self.assertNotIn("L'Hospital", covered)

    def test_ab_drops_bc_only_topics(self):
        note = grounding_note(resolve("AP Calculus AB", "8"))
        self.assertIn("This is AB", note)
        self.assertIn("6.9 Integrating Using Substitution", note)
        self.assertNotIn("6.11", note)
        self.assertNotIn("8.13", note)
        self.assertNotIn("Unit 9", note)
        bc = grounding_note(resolve("AP Calculus BC", "8"))
        self.assertIn("6.11 Integrating Using Integration by Parts", bc)
        self.assertIn("Unit 9", bc)

    def test_last_unit_has_nothing_later(self):
        self.assertNotIn("Not covered yet", grounding_note(resolve("AP Chemistry", "9")))

    def test_any_order_course(self):
        note = grounding_note(resolve("AP Computer Science Principles", "3"))
        self.assertIn("any order", note)
        self.assertIn("Big Idea 3", note)

    def test_note_stays_a_reasonable_size(self):
        for course in load_courses().values():
            for u in course.units:
                self.assertLess(len(grounding_note(curriculum.Level(course, u))), 9000, f"{course.id} {u.number}")

    def test_tool_result(self):
        level, result = curriculum.tool_result("AP Physics 1", "3")
        self.assertTrue(result["ok"])
        self.assertIn("Work, Energy, and Power", result["level"])
        self.assertIn("no calculus", result["grounding"])
        _, bad = curriculum.tool_result("AP Physics 1", "40")
        self.assertFalse(bad["ok"])
        self.assertIn("Kinematics", bad["error"])
        _, bad = curriculum.tool_result("Cooking", "1")
        self.assertIn("AP Chemistry", bad["error"])


class FakeLive:
    def __init__(self):
        self.tool_responses = []
        self.turns = []

    async def send_tool_response(self, function_responses):
        self.tool_responses.extend(function_responses)

    async def send_client_content(self, turns, turn_complete):
        self.turns.append((turns["parts"][0]["text"], turn_complete))


class TutorWiringTest(unittest.TestCase):
    def test_prompt_and_tool(self):
        self.assertIn(GROUNDING_RULES, build_tutor_system_instruction())
        names = [fd.name for tool in build_tutor_tool_declarations() for fd in tool.function_declarations]
        self.assertIn(TOOL_NAME, names)

    def test_practice_problem_carries_grounding_once_per_unit(self):
        practice = PracticeSession()
        _, first = practice.problem("precalc-1")
        self.assertIn("Course level: AP Precalculus, Unit 1", first["grounding"])
        _, second = practice.problem("precalc-1", difficulty="harder")
        self.assertNotIn("grounding", second)
        _, other = practice.problem("calc-2")
        self.assertIn("Unit 2: Differentiation", other["grounding"])

    def test_set_course_unit_then_same_again(self):
        practice = PracticeSession()
        _, result = practice.set_course_unit("AP Biology", "Heredity")
        self.assertIn("Course level: AP Biology, Unit 5", result["grounding"])
        _, again = practice.set_course_unit("AP Bio", "5")
        self.assertNotIn("grounding", again)
        self.assertIn("Already set", again["note"])

    def _run(self, *messages):
        sent = []

        async def send(obj):
            sent.append(obj)

        relay = TutorSession(client_ws=None, send=send)
        relay.session = FakeLive()

        async def go():
            for m in messages:
                if "functionCalls" in m:  # a tool call from the live model
                    await relay.run_server_tools({"toolCall": m})
                else:
                    await relay.on_client_message(m)

        asyncio.run(go())
        return relay, sent

    def test_session_answers_set_course_unit(self):
        relay, sent = self._run(
            {"functionCalls": [{"id": "g1", "name": TOOL_NAME, "args": {"course": "AP Precalculus", "unit": "2"}}]},
        )
        self.assertEqual(sent, [])  # no board
        [resp] = relay.session.tool_responses
        self.assertEqual(resp["id"], "g1")
        self.assertIn("2.9 Logarithmic Expressions", resp["response"]["grounding"])

    def test_tap_on_a_unit_tells_the_tutor_what_is_covered(self):
        relay, _sent = self._run({"type": "practice_pick", "unit": "calc-1"})
        [(text, reply)] = relay.session.turns
        self.assertTrue(reply)
        self.assertIn("Course level: AP Calculus AB and BC, Unit 1: Limits and Continuity", text)
        self.assertNotIn(PROBLEM_TOOL_NAME + " again", text)


class FetchScriptTest(unittest.TestCase):
    SAMPLE = "\n".join([
        "UNIT 1",
        "Limits and Continuity",
        "UNIT 1: LIMITS AND CONTINUITY",
        "TOPIC 1.1",
        "Introducing Calculus: Can Change",
        "Occur at an Instant?",
        "Required Course Content",
        "TOPIC 1.2 Defining Limits and Using Limit Notation",
        "SUGGESTED SKILL",
        "TOPIC 1.2 Defining Limits and Using Limit Notation",
        "UNIT 2",
        "Differentiation: Definition and",
        "Fundamental Properties",
        "TOPIC 2.1",
        "Defining Average and Instantaneous Rates of Change at a Point",
        "ENDURING UNDERSTANDING",
    ])

    def test_parses_headings_across_lines(self):
        fetch = _load_fetch_script()
        found = fetch.parse_ced_text(self.SAMPLE)
        self.assertEqual(found["units"][1], "Limits and Continuity")
        self.assertEqual(found["units"][2], "Differentiation: Definition and Fundamental Properties")
        self.assertEqual(found["topics"]["1.1"], "Introducing Calculus: Can Change Occur at an Instant?")
        self.assertEqual(found["topics"]["1.2"], "Defining Limits and Using Limit Notation")
        self.assertEqual(found["topics"]["2.1"], "Defining Average and Instantaneous Rates of Change at a Point")

    def test_merge_updates_titles_and_clears_unverified(self):
        fetch = _load_fetch_script()
        doc = {"units": [
            {"number": 1, "title": "Limits and Continuity", "topics": [
                {"code": "1.1", "title": "Old title", "unverified": True},
                {"code": "1.2", "title": "Defining Limits and Using Limit Notation", "unverified": True},
                {"code": "1.3", "title": "Not in sample"},
            ]},
        ]}
        report = fetch.merge(doc, fetch.parse_ced_text(self.SAMPLE))
        topics = doc["units"][0]["topics"]
        self.assertEqual(topics[0], {"code": "1.1", "title": "Introducing Calculus: Can Change Occur at an Instant?"})
        self.assertNotIn("unverified", topics[1])
        self.assertEqual(doc["units"][1]["number"], 2)
        text = "\n".join(report)
        self.assertIn("~ 1.1", text)
        self.assertIn("! topic 1.3 not seen", text)
        self.assertRegex(text, re.compile(r"\+ unit 2 "))


if __name__ == "__main__":
    unittest.main()
