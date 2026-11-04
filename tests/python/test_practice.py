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


class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.catalog = load_catalog()

    def test_courses_and_units_come_from_the_animation_index(self):
        names = [c.name for c in self.catalog.courses]
        self.assertEqual(names, ["AP Precalculus", "AP Calculus AB / BC", "AP Statistics"])
        counts = {c.id: [u.number for u in c.units] for c in self.catalog.courses}
        self.assertEqual(counts["precalc"], [1, 2, 3])
        self.assertEqual(counts["calc"], list(range(1, 11)))
        self.assertEqual(counts["stats"], list(range(1, 10)))
        self.assertTrue(self.catalog.units["calc-9"].bc_only)
        self.assertTrue(self.catalog.units["calc-10"].bc_only)
        self.assertFalse(self.catalog.units["calc-6"].bc_only)
        self.assertIn("The power rule", self.catalog.units["calc-2"].topics)

    def test_every_unit_has_at_least_three_problems(self):
        for uid, unit in self.catalog.units.items():
            self.assertGreaterEqual(len(self.catalog.unit_problems(unit)), 3, uid)

    def test_bank_entries_are_well_formed(self):
        ids = [p["id"] for p in PROBLEMS]
        self.assertEqual(len(ids), len(set(ids)))
        for p in PROBLEMS:
            self.assertIn(p["unit"], self.catalog.units, p["id"])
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
        self.assertIsNone(c.course("chemistry"))


class PracticeSessionTest(unittest.TestCase):
    def test_menu_then_units(self):
        p = PracticeSession()
        board, result = p.menu()
        self.assertEqual(board["kind"], "practice_menu")
        self.assertEqual([i["course"] for i in board["items"]], ["precalc", "calc", "stats"])
        self.assertTrue(result["ok"])
        board, result = p.menu("AP Statistics")
        self.assertEqual(len(board["items"]), 10)  # 9 units + back
        self.assertTrue(board["items"][-1]["back"])
        self.assertEqual(result["units"][0]["unit"], "stats-1")
        board, result = p.menu("AP Calculus")
        self.assertEqual(board["items"][9]["badge"], "BC only")
        _, result = p.menu("chemistry")
        self.assertFalse(result["ok"])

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

        relay = TutorSession(mode="tutor", client_ws=None, send=send)
        relay.session = FakeLive()

        async def go():
            for m in messages:
                await relay.on_client_message(m)

        asyncio.run(go())
        return relay, sent

    def test_tool_call_shows_the_board_and_answers(self):
        relay, sent = self.run_messages(
            {"type": "practice_request", "id": "c1", "name": MENU_TOOL_NAME, "args": {}},
            {"type": "practice_request", "id": "c2", "name": PROBLEM_TOOL_NAME, "args": {"unit": "stats-4"}},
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
        self.assertEqual(boards[2]["title"], "What do you want to practise?")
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
        self.assertEqual(sent[0]["board"]["title"], "What do you want to practise?")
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
        self.assertEqual(sorted(boards["units"]), ["calc", "precalc", "stats"])
        self.assertEqual(len(boards["units"]["calc"]["items"]), 11)


if __name__ == "__main__":
    unittest.main()
