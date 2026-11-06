"""Practice mode (python_backend/practice.py, practice_problems.py) and
its session handling in tutor_session.py."""
from __future__ import annotations

import asyncio
import re
import unittest

from python_backend.practice import (
    MENU_TOOL_NAME,
    PROBLEM_TOOL_NAME,
    PracticeSession,
    load_catalog,
    practice_rules,
)
from python_backend.practice_problems import PROBLEMS
from python_backend.tutor_mode import (
    BOARD_TOOL_NAMES,
    build_tutor_system_instruction,
    build_tutor_tool_declarations,
)
from python_backend.tutor_session import TutorSession


ALL_COURSES = ["precalc", "calc", "stats", "physics-1", "physics-2", "physics-c-mech", "physics-c-em", "chemistry", "biology", "environmental-science", "computer-science-a", "computer-science-principles", "microeconomics", "macroeconomics", "psychology", "human-geography", "us-government", "music-theory"]


class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.catalog = load_catalog()

    def test_courses_and_units_come_from_the_animation_index(self):
        names = [c.name for c in self.catalog.courses]
        self.assertEqual(names[:3], ["AP Precalculus", "AP Calculus AB / BC", "AP Statistics"])
        self.assertEqual([c.id for c in self.catalog.courses], ALL_COURSES)
        counts = {c.id: [u.number for u in c.units] for c in self.catalog.courses}
        self.assertEqual(counts["precalc"], [1, 2, 3])
        self.assertEqual(counts["calc"], list(range(1, 11)))
        self.assertEqual(counts["stats"], list(range(1, 10)))
        self.assertTrue(self.catalog.units["calc-9"].bc_only)
        self.assertTrue(self.catalog.units["calc-10"].bc_only)
        self.assertFalse(self.catalog.units["calc-6"].bc_only)
        self.assertIn("The power rule", self.catalog.units["calc-2"].topics)
        # CED unit numbers: Physics 2 continues at 9, Physics C: E&M at 8.
        self.assertEqual(counts["physics-1"], list(range(1, 9)))
        self.assertEqual(counts["physics-c-mech"], list(range(1, 8)))
        self.assertEqual(counts["physics-2"], list(range(9, 16)))
        self.assertEqual(counts["physics-c-em"], list(range(8, 14)))
        self.assertEqual(counts["chemistry"], list(range(1, 10)))
        self.assertEqual(counts["biology"], list(range(1, 9)))
        self.assertEqual(counts["environmental-science"], list(range(1, 10)))
        self.assertEqual(counts["computer-science-a"], [1, 2, 3, 4])
        self.assertEqual(counts["computer-science-principles"], [1, 2, 3, 4, 5])
        self.assertEqual(counts["microeconomics"], list(range(1, 7)))
        self.assertEqual(counts["macroeconomics"], list(range(1, 7)))
        # Shared scenes feed both courses: Mech units, and Micro 1 for macro.
        self.assertTrue(set(self.catalog.units["physics-1-3"].topics) & set(self.catalog.units["physics-c-mech-3"].topics))
        self.assertEqual(self.catalog.units["macroeconomics-1"].topics, self.catalog.units["microeconomics-1"].topics)
        self.assertNotIn("physics-c-mech-8", self.catalog.units)  # fluids is Physics 1 only
        self.assertEqual(self.catalog.units["chemistry-7"].name, "AP Chemistry Unit 7: Equilibrium")

    def test_every_unit_has_enough_problems(self):
        # Three per math unit, at least two elsewhere (the tutor writes
        # more in the same style when a unit runs out).
        for uid, unit in self.catalog.units.items():
            least = 3 if unit.course in ("precalc", "calc", "stats") else 2
            self.assertGreaterEqual(len(self.catalog.unit_problems(unit)), least, uid)

    def test_bank_entries_are_well_formed(self):
        ids = [p["id"] for p in PROBLEMS]
        self.assertEqual(len(ids), len(set(ids)))
        for p in PROBLEMS:
            self.assertIn(p["unit"], self.catalog.units, p["id"])
            for other in p.get("also") or ():
                self.assertIn(other, self.catalog.units, p["id"])
            self.assertIn(p["level"], (1, 2, 3), p["id"])
            for key in ("topic", "problem", "answer"):
                self.assertTrue(str(p.get(key) or "").strip(), (p["id"], key))
            # Math is wrapped in $...$ pairs (money is spelled out).
            self.assertEqual(p["problem"].count("$") % 2, 0, p["id"])
            self.assertNotIn("dollars$", p["problem"], p["id"])

    def test_finding_units_and_courses(self):
        c = self.catalog
        self.assertEqual(c.unit("calc-2").id, "calc-2")
        self.assertEqual(c.unit("Calc 2").id, "calc-2")
        self.assertEqual(c.unit("Calc 10: Infinite sequences and series").id, "calc-10")
        self.assertEqual(c.unit("precalc unit 3").id, "precalc-3")
        self.assertEqual(c.unit("statistics 4").id, "stats-4")
        self.assertEqual(c.unit("unit 5", c.course("stats")).id, "stats-5")
        self.assertEqual(c.unit("chi-square tests").id, "stats-8")
        self.assertEqual(c.unit("series").id, "calc-10")
        self.assertIsNone(c.unit("knitting patterns"))
        self.assertEqual(c.course("AP Calculus").id, "calc")
        self.assertEqual(c.course("calc BC").id, "calc")
        self.assertEqual(c.course("precalculus").id, "precalc")
        self.assertEqual(c.course("AP Stats").id, "stats")
        self.assertEqual(c.course("chemistry").id, "chemistry")
        self.assertEqual(c.course("AP Physics 1").id, "physics-1")
        self.assertEqual(c.course("physics 2").id, "physics-2")
        self.assertEqual(c.course("AP Physics C: Mechanics").id, "physics-c-mech")
        self.assertEqual(c.course("physics C E&M").id, "physics-c-em")
        self.assertEqual(c.course("APES").id, "environmental-science")
        self.assertEqual(c.course("AP Macro").id, "macroeconomics")
        self.assertEqual(c.course("AP Comp Sci A").id if c.course("AP Comp Sci A") else None, None)
        self.assertEqual(c.course("computer science principles").id, "computer-science-principles")
        self.assertIsNone(c.course("knitting"))
        self.assertEqual(c.unit("chemistry unit 7").id, "chemistry-7")
        self.assertEqual(c.unit("physics 2 unit 12").id, "physics-2-12")
        self.assertEqual(c.unit("Phys 9").id, "physics-2-9")
        self.assertEqual(c.unit("unit 3", c.course("physics c mechanics")).id, "physics-c-mech-3")
        self.assertIsNone(c.unit("unit 1", c.course("physics 2")))


class CourseGroupsTest(unittest.TestCase):
    def test_every_course_has_a_subject_and_short_name(self):
        from python_backend.practice import COURSES, COURSE_SHORT, COURSE_SUBJECT, SUBJECTS
        for c in COURSES:
            self.assertIn(COURSE_SUBJECT.get(c.id), SUBJECTS, c.id)
            self.assertTrue(COURSE_SHORT.get(c.id), c.id)
            self.assertNotIn("AP ", COURSE_SHORT[c.id])

    def test_courses_board_is_grouped_in_subject_order(self):
        from python_backend.practice import SUBJECTS, courses_board, load_catalog
        items = courses_board(load_catalog())["items"]
        groups = [i["group"] for i in items]
        self.assertEqual(groups, sorted(groups, key=SUBJECTS.index))
        calc = next(i for i in items if i["course"] == "calc")
        self.assertEqual(calc["label"], "Calculus AB / BC")
        self.assertIn("AP Calculus AB / BC", calc["keywords"])
        self.assertIn("calculus", calc["keywords"])


class PracticeSessionTest(unittest.TestCase):
    def test_menu_then_units(self):
        p = PracticeSession()
        board, result = p.menu()
        self.assertEqual(board["kind"], "practice_menu")
        self.assertEqual([i["course"] for i in board["items"]], ALL_COURSES)
        self.assertTrue(result["ok"])
        board, result = p.menu("AP Statistics")
        self.assertEqual(len(board["items"]), 10)  # 9 units + back
        self.assertTrue(board["items"][-1]["back"])
        self.assertEqual(result["units"][0]["unit"], "stats-1")
        board, result = p.menu("AP Calculus")
        self.assertEqual(board["items"][9]["badge"], "BC only")
        _, result = p.menu("knitting")
        self.assertFalse(result["ok"])
        board, result = p.menu("AP Physics 2")
        self.assertEqual(board["items"][0]["kicker"], "Unit 9")

    def test_problems_start_easy_and_never_show_the_answer(self):
        p = PracticeSession()
        board, result = p.problem("calc-2")
        self.assertEqual(board["kind"], "practice_problem")
        self.assertEqual(result["level"], "warm-up")
        self.assertIn("answer", result)
        self.assertNotIn("answer", board)
        self.assertNotIn(result["answer"], board["content"])
        self.assertIn("Unit 2", board["heading"])
        first = p.current["id"]
        _, harder = p.problem("calc-2", difficulty="harder")
        self.assertEqual(harder["level"], "standard")
        self.assertNotEqual(p.current["id"], first)

    def test_topic_picks_a_matching_problem(self):
        p = PracticeSession()
        _, result = p.problem("calc-3", topic="implicit differentiation")
        self.assertIn("x^2 + y^2 = 25", result["problem"])

    def test_runs_out_then_asks_for_its_own_problem(self):
        p = PracticeSession()
        n = len(p.catalog.unit_problems(p.catalog.units["stats-9"]))
        for _ in range(n):
            board, result = p.problem("stats-9")
            self.assertIsNotNone(board)
        board, result = p.problem("stats-9")
        self.assertIsNone(board)
        self.assertEqual(result["status"], "write_your_own")
        self.assertIn("ownProblem", result["message"])
        board, result = p.problem("stats-9", own_problem="Find $t$ for $b = 1.2$ and $SE_b = 0.4$.")
        self.assertEqual(board["content"], "Find $t$ for $b = 1.2$ and $SE_b = 0.4$.")
        self.assertTrue(result["ok"])

    def test_unknown_unit_lists_the_options(self):
        p = PracticeSession()
        p.menu("precalc")
        _, result = p.problem("unit 9")
        self.assertFalse(result["ok"])
        self.assertIn("precalc-1", result["error"])

    def test_pick_notes(self):
        p = PracticeSession()
        _, result = p.problem("precalc-1")
        note = p.pick_note("Precalc 1", result)
        self.assertIn(result["answer"], note)
        self.assertIn("never say it", note)
        _, result = p.menu("calc")
        self.assertIn("calc-10", p.pick_note("AP Calculus", result))


class PromptTest(unittest.TestCase):
    def test_tools_and_rules_are_offered(self):
        names = [fd.name for t in build_tutor_tool_declarations() for fd in t.function_declarations]
        self.assertIn(MENU_TOOL_NAME, names)
        self.assertIn(PROBLEM_TOOL_NAME, names)
        self.assertIn(MENU_TOOL_NAME, BOARD_TOOL_NAMES)
        prompt = build_tutor_system_instruction()
        self.assertIn("Practice mode", prompt)
        self.assertIn("AP Statistics (9 units)", prompt)
        self.assertIn(practice_rules(), prompt)


class FakeLive:
    def __init__(self):
        self.tool_responses = []
        self.turns = []

    async def send_tool_response(self, function_responses):
        self.tool_responses.extend(function_responses)

    async def send_client_content(self, turns, turn_complete):
        self.turns.append((turns["parts"][0]["text"], turn_complete))


class SessionHandlingTest(unittest.TestCase):
    def run_messages(self, *messages):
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

    def test_tool_call_shows_the_board_and_answers(self):
        relay, sent = self.run_messages(
            {"functionCalls": [{"id": "c1", "name": MENU_TOOL_NAME, "args": {}}]},
            {"functionCalls": [{"id": "c2", "name": PROBLEM_TOOL_NAME, "args": {"unit": "stats-4"}}]},
        )
        self.assertEqual([m["board"]["kind"] for m in sent], ["practice_menu", "practice_problem"])
        ids = [r["id"] for r in relay.session.tool_responses]
        self.assertEqual(ids, ["c1", "c2"])
        self.assertIn("answer", relay.session.tool_responses[1]["response"])
        self.assertEqual(relay.session.turns, [])

    def test_taps_show_the_next_board_and_ask_for_a_reply(self):
        relay, sent = self.run_messages(
            {"type": "practice_pick", "course": "calc"},
            {"type": "practice_pick", "unit": "calc-5"},
            {"type": "practice_pick", "back": True},
        )
        boards = [m["board"] for m in sent]
        self.assertEqual(boards[0]["title"], "AP Calculus AB / BC")
        self.assertEqual(boards[1]["kind"], "practice_problem")
        self.assertEqual(boards[2]["title"], "Which AP course?")
        texts = [t for t, reply in relay.session.turns]
        self.assertTrue(all(reply for _, reply in relay.session.turns))
        self.assertIn("Calc 5", texts[1])
        self.assertIn("Answer, only for you", texts[1])
        self.assertIn("course list", texts[2])
        self.assertFalse(re.search(r"\bNone\b", " ".join(texts)))

    def test_courses_button_and_a_unit_picked_before_start(self):
        relay, sent = self.run_messages(
            {"type": "practice_pick", "open": True},
            {"type": "practice_pick", "unit": "stats-1", "pending": True},
        )
        self.assertEqual(sent[0]["board"]["title"], "Which AP course?")
        self.assertEqual(sent[1]["board"]["kind"], "practice_problem")
        texts = [t for t, _ in relay.session.turns]
        self.assertIn("opened the Courses menu", texts[0])
        self.assertIn("Before the session started", texts[1])
        self.assertIn("Answer, only for you", texts[1])


class CatalogEndpointTest(unittest.TestCase):
    def test_catalog_boards(self):
        from python_backend.practice import catalog_boards

        boards = catalog_boards()
        self.assertEqual(boards["courses"]["kind"], "practice_menu")
        self.assertEqual(sorted(boards["units"]), sorted(ALL_COURSES))
        self.assertEqual(len(boards["units"]["calc"]["items"]), 11)


if __name__ == "__main__":
    unittest.main()
