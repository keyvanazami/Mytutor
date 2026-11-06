"""Learner profiles, practice history, the skill tree and knowledge
tracing (learners.py, skill_tree.py, mastery.py, practice.py with a
learner, the /api/learners routes)."""
from __future__ import annotations

import json
import tempfile
import unittest

from python_backend import mastery as kt
from python_backend import skill_tree
from python_backend.learners import LearnerHistory, LearnerStore, own_problem_id
from python_backend.practice import PracticeSession
from python_backend.practice_problems import PROBLEMS
from python_backend.progress_report import homework_events


class StoreCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = LearnerStore(self.tmp.name)


class LearnerStoreTest(StoreCase):
    def test_profiles(self):
        self.assertEqual(self.store.list(), [])
        first = self.store.ensure_default("Sam")
        self.assertEqual(first["name"], "Sam")
        # Runs once: a second start keeps the same learner.
        self.assertEqual(self.store.ensure_default("Other")["id"], first["id"])
        ava = self.store.create("  Ava   Lee ")
        self.assertEqual(ava["name"], "Ava Lee")
        self.assertEqual([p["name"] for p in self.store.list()], ["Sam", "Ava Lee"])
        self.assertEqual(self.store.default_id(), first["id"])
        self.store.update(ava["id"], name="Ava", avatar="puffo", recent_courses=["calc", "stats", "bio", "x"], default=True)
        self.assertEqual(self.store.get(ava["id"])["recent_courses"], ["calc", "stats", "bio"])
        self.assertEqual(self.store.default_id(), ava["id"])
        with self.assertRaises(ValueError):
            self.store.create("   ")
        self.assertIsNone(self.store.get("../etc"))
        self.assertTrue(self.store.delete(ava["id"]))
        self.assertEqual(self.store.default_id(), first["id"])
        self.assertFalse(self.store.delete(ava["id"]))

    def test_resolve_falls_back_to_default(self):
        sam = self.store.ensure_default("Sam")
        self.assertEqual(self.store.resolve("nope")["id"], sam["id"])
        self.assertEqual(self.store.resolve(None)["id"], sam["id"])

    def test_history_append_reset(self):
        sam = self.store.ensure_default("Sam")
        self.store.append(sam["id"], {"kind": "served", "problem": "c3-chain-rule"})
        # A half-written line (crash) is skipped, not fatal.
        with (self.store.root / sam["id"] / "history.jsonl").open("a") as fh:
            fh.write('{"kind": "res')
        self.store.append(sam["id"], {"kind": "served", "problem": "c3-implicit"})
        self.assertEqual([e["problem"] for e in self.store.history(sam["id"])], ["c3-chain-rule", "c3-implicit"])
        self.assertTrue(self.store.reset(sam["id"]))
        self.assertEqual(self.store.history(sam["id"]), [])
        self.assertIsNotNone(self.store.get(sam["id"]))

    def test_own_problem_id_ignores_spacing_and_case(self):
        self.assertEqual(own_problem_id("Find  $x$."), own_problem_id("find $x$. "))
        self.assertNotEqual(own_problem_id("a"), own_problem_id("b"))


class SkillTreeTest(unittest.TestCase):
    def test_tree_is_valid(self):
        tree = skill_tree.load_tree()
        self.assertGreater(len(tree.skills), 1000)
        self.assertEqual(skill_tree.validate(tree), [])

    def test_default_edges_follow_ced_order(self):
        tree = skill_tree.load_tree()
        self.assertEqual(tree.prereqs["calc/2.6"], ("calc/2.5",))
        # A unit's first topic needs the last of the unit before.
        self.assertEqual(tree.prereqs["chemistry/2.1"], ("chemistry/1.8",))
        # Hand-written edges replace the default and may cross courses.
        self.assertIn("precalc/2.11", tree.prereqs["calc/2.7"])
        # CS Principles' Big Ideas are taught in any order.
        self.assertEqual(tree.prereqs["computer-science-principles/2.1"], ())

    def test_validate_finds_cycles_and_forward_edges(self):
        tree = skill_tree.load_tree()
        bad = skill_tree.Tree(dict(tree.skills), dict(tree.prereqs))
        bad.prereqs["calc/1.1"] = ("calc/2.1",)
        bad.prereqs["precalc/1.1"] = ("nope/1.1",)
        errors = skill_tree.validate(bad)
        self.assertTrue(any("calc/1.1" in e and "not earlier" in e for e in errors))
        self.assertTrue(any("unknown prerequisite nope/1.1" in e for e in errors))

    def test_every_bank_problem_is_tagged_in_its_course(self):
        tree = skill_tree.load_tree()
        from python_backend import curriculum

        for p in PROBLEMS:
            tags = tree.problem_tags.get(p["id"])
            self.assertTrue(tags, p["id"])
            course = curriculum.level_for_practice_unit(p["unit"]).course.id
            for sid in tags:
                self.assertIn(sid, tree.skills, p["id"])
                self.assertEqual(tree.skills[sid].course, course, p["id"])

    def test_tags_file_is_current(self):
        # scripts/build_skill_tree.py tags writes it; rerun after adding problems.
        import importlib.util
        from pathlib import Path

        path = Path(__file__).resolve().parents[2] / "scripts" / "build_skill_tree.py"
        spec = importlib.util.spec_from_file_location("build_skill_tree", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        stored = json.loads(skill_tree.PROBLEM_TAGS.read_text())["problems"]
        self.assertEqual(stored, mod.build_tags())

    def test_guess_skills(self):
        cands = skill_tree.skills_for_practice_unit("calc-3")
        self.assertEqual(skill_tree.guess_skills("", cands, topic="implicit differentiation")[0], "calc/3.2")
        self.assertEqual(skill_tree.guess_skills("zzz qqq", cands), [])
        # Old 9-unit Stats numbering maps onto the new CED units.
        self.assertEqual({s.unit for s in skill_tree.skills_for_practice_unit("stats-7")}, {4})


class MasteryTest(unittest.TestCase):
    def test_bkt_update(self):
        p = kt.bkt_update(kt.PRIOR, 1.0)
        # P(L|right) = .15*.9/(.15*.9+.85*.2) = .4426; then learn: + .5574*.15
        self.assertAlmostEqual(p, 0.4426 + (1 - 0.4426) * 0.15, places=3)
        self.assertLess(kt.bkt_update(0.5, 0.0), 0.5)
        # Half weight moves half as far.
        full, half = kt.bkt_update(0.3, 1.0), kt.bkt_update(0.3, 1.0, 0.5)
        self.assertAlmostEqual(half - 0.3, (full - 0.3) / 2, places=6)
        # A right exam-style answer says more (lower guess).
        self.assertGreater(kt.bkt_update(0.3, 1.0, level=3), kt.bkt_update(0.3, 1.0))

    def test_compute_states_and_prereq_nudge(self):
        events = [{"kind": "result", "skills": ["calc/2.6"], "outcome": "alone", "t": f"2026-11-0{i}"} for i in range(1, 5)]
        m = kt.compute(events)
        self.assertEqual(m["calc/2.6"].state, "got")
        self.assertEqual(m["calc/2.6"].attempts, 4)
        # Its prerequisite got a nudge but no attempt.
        self.assertGreater(m["calc/2.5"].p, kt.PRIOR)
        self.assertEqual(m["calc/2.5"].attempts, 0)
        # served lines, unknown outcomes and unknown skills are ignored
        m2 = kt.compute([{"kind": "served", "skills": ["calc/2.6"]},
                         {"kind": "result", "skills": ["calc/2.6"], "outcome": "weird"},
                         {"kind": "result", "skills": ["nope/1"], "outcome": "alone"}])
        self.assertEqual(m2, {})

    def test_outcomes_order(self):
        def after(outcome):
            return kt.compute([{"kind": "result", "skills": ["calc/2.6"], "outcome": outcome}])["calc/2.6"].p
        self.assertGreater(after("alone"), after("hints"))
        self.assertGreater(after("hints"), after("shown_steps"))
        hw = kt.compute([{"kind": "homework", "skills": ["calc/2.6"], "outcome": "alone"}])["calc/2.6"].p
        self.assertLess(hw, after("alone"))

    def test_next_skills_prefers_untried_ready_then_weak(self):
        skills = skill_tree.load_tree().unit_skills("calc", 2)
        m = kt.compute([{"kind": "result", "skills": ["calc/2.1"], "outcome": "alone"}] * 4
                       + [{"kind": "result", "skills": ["calc/2.2"], "outcome": "shown_steps"}] * 3)
        order = [s.id for s in kt.next_skills(skills, m)]
        self.assertEqual(order[-1], "calc/2.1")  # got it: last
        # 2.3 needs 2.2, which is still weak: after the ready ones
        self.assertLess(order.index("calc/2.2"), order.index("calc/2.3"))

    def test_unit_rollup(self):
        skills = skill_tree.load_tree().unit_skills("calc", 2)
        self.assertEqual(kt.unit_rollup({}, skills)["state"], "new")
        m = kt.compute([{"kind": "result", "skills": ["calc/2.1"], "outcome": "alone"}] * 5)
        # One topic of ten got: the unit is not got yet.
        self.assertEqual(kt.unit_rollup(m, skills)["state"], "getting")

    def test_tutor_note(self):
        self.assertEqual(kt.tutor_note("Student", [], {}), "")
        self.assertIn("Sam", kt.tutor_note("Sam Lee", [], {}))
        events = ([{"kind": "result", "course": "calc", "skills": ["calc/3.1"], "outcome": "alone", "t": "1"}] * 4
                  + [{"kind": "result", "course": "calc", "skills": ["calc/3.2"], "outcome": "shown_steps", "t": "2"}])
        note = kt.tutor_note("Sam", events, kt.compute(events))
        self.assertIn("The Chain Rule", note)
        self.assertIn("Implicit Differentiation", note)
        self.assertIn("AP Calculus", note)
        self.assertIn("Never mention scores", note)
        self.assertLess(len(note.split()), 130)

    def test_profile_summary(self):
        self.assertEqual(kt.profile_summary([])["timeline"], [])
        events = ([{"kind": "result", "skills": ["calc/3.1"], "outcome": "alone", "t": "2026-11-01T10:00:00Z"}] * 4
                  + [{"kind": "served", "skills": ["calc/3.2"], "t": "2026-11-02T10:00:00Z"},
                     {"kind": "result", "skills": ["calc/3.2"], "outcome": "skipped", "t": "2026-11-02T10:01:00Z"},
                     {"kind": "result", "skills": ["calc/3.3"], "outcome": "hints", "t": "2026-11-03T10:00:00Z"},
                     {"kind": "homework", "skills": ["calc/2.1"], "outcome": "alone", "t": "2026-11-03T20:00:00Z"}])
        p = kt.profile_summary(events)
        self.assertEqual((p["problems"], p["homework"], p["days_active"]), (6, 1, 3))
        self.assertEqual(p["independence"], 80)  # 4 of 5, the skip left out
        self.assertEqual((p["first"], p["last"]), ("2026-11-01", "2026-11-03"))
        self.assertEqual(p["topics"]["tried"], 4)
        self.assertEqual(p["courses"]["calc"]["tried"], 4)
        self.assertEqual([d["date"] for d in p["timeline"]], ["2026-11-01", "2026-11-02", "2026-11-03"])
        self.assertEqual([d["tried"] for d in p["timeline"]], [1, 2, 4])
        self.assertEqual(p["timeline"][0]["got"], 1)
        self.assertEqual(p["timeline"][0]["problems"], 4)


class PracticeWithLearnerTest(StoreCase):
    def setUp(self):
        super().setUp()
        self.sam = self.store.ensure_default("Sam")

    def session(self) -> PracticeSession:
        return PracticeSession(learner=LearnerHistory(self.store, self.sam["id"], "s1"))

    def test_never_repeats_across_sessions(self):
        first = self.session()
        seen = set()
        for _ in range(3):
            _b, r = first.problem("calc-2")
            seen.add(r["problem"])
        second = self.session()
        for _ in range(10):
            _b, r = second.problem("calc-2")
            if r.get("status") == "write_your_own":
                break
            self.assertNotIn(r["problem"], seen)
            seen.add(r["problem"])
        self.assertEqual(r.get("status"), "write_your_own")

    def test_served_and_result_lines(self):
        p = self.session()
        p.problem("calc-3")
        _b, res = p.record_result("hints", {"concept": 1, "bogus": 3})
        self.assertEqual(res["recorded"], "hints")
        kinds = [(e["kind"], e.get("outcome")) for e in self.store.history(self.sam["id"])]
        self.assertEqual(kinds, [("served", None), ("result", "hints")])
        last = self.store.history(self.sam["id"])[-1]
        self.assertEqual(last["hints"], {"concept": 1})
        self.assertEqual(last["session"], "s1")
        self.assertTrue(last["skills"])
        # nothing owed any more
        self.assertIn("Nothing to record", p.record_result("alone")[1]["note"])
        self.assertFalse(p.record_result("great")[1]["ok"])

    def test_next_problem_without_result_counts_as_skipped(self):
        p = self.session()
        p.problem("calc-3")
        p.problem("calc-3", difficulty="harder")
        kinds = [(e["kind"], e.get("outcome")) for e in self.store.history(self.sam["id"])]
        self.assertEqual(kinds, [("served", None), ("result", "skipped"), ("served", None)])

    def test_no_unit_picks_next_topic_in_the_course(self):
        p = self.session()
        self.assertFalse(p.problem()[1]["ok"])  # no course known yet
        p.menu("AP Calculus")
        _b, r = p.problem()
        self.assertTrue(r["ok"], r)
        self.assertIn("why", r)
        self.assertTrue(p.current["unit"].startswith("calc-"))
        # A later session starts in the course they did last.
        q = self.session()
        self.assertTrue(q.problem()[1]["ok"])
        self.assertTrue(q.current["unit"].startswith("calc-"))

    def test_covered_units_limit_the_pick(self):
        p = self.session()
        p.set_course_unit("AP Calculus AB", "2")
        for _ in range(5):
            _b, r = p.problem()
            if not r.get("ok"):
                break
            self.assertIn(p.current["unit"], ("calc-1", "calc-2"))
            p.record_result("alone")

    def test_mastery_sets_the_starting_level(self):
        tree = skill_tree.load_tree()
        events = []
        for sid in skill_tree.skills_for_practice_unit("calc-2", tree):
            events += [{"kind": "result", "skills": [sid.id], "outcome": "alone"}] * 3
        for e in events:
            self.store.append(self.sam["id"], e)
        _b, r = self.session().problem("calc-2")
        self.assertIn(r["level"], ("standard", "exam style"))
        # A new learner starts at a warm-up.
        other = self.store.create("Ava")
        _b, r2 = PracticeSession(learner=LearnerHistory(self.store, other["id"])).problem("calc-2")
        self.assertEqual(r2["level"], "warm-up")

    def test_own_problems_are_remembered(self):
        p = self.session()
        p.used |= {q["id"] for q in p.catalog.unit_problems(p.catalog.units["calc-2"])}
        p.problem("calc-2", own_problem="Differentiate $x^5$.")
        _b, r = self.session().problem("calc-2", topic="nothing like this")
        self.assertEqual(r["status"], "write_your_own")
        self.assertIn("Differentiate $x^5$.", r["message"])
        served = self.store.history(self.sam["id"])[0]
        self.assertEqual(served["problem"], own_problem_id("Differentiate $x^5$."))
        self.assertTrue(served["skills"])

    def test_unit_states_on_the_menu(self):
        self.store.append(self.sam["id"], {"kind": "result", "skills": ["calc/2.1"], "outcome": "shown_steps"})
        board, _r = self.session().menu("AP Calculus")
        states = {it.get("unit"): it.get("state") for it in board["items"]}
        self.assertEqual(states["calc-2"], "working")
        self.assertEqual(states["calc-5"], "new")

    def test_without_learner_nothing_changes(self):
        p = PracticeSession()
        _b, r = p.problem("calc-2")
        self.assertEqual(r["level"], "warm-up")
        self.assertNotIn("recordPracticeResult", r["note"])
        self.assertEqual(p.record_result("alone")[1]["note"], "Recorded.")


class HomeworkEventsTest(unittest.TestCase):
    def test_from_report(self):
        report = {"id": "r1", "analysis": {"problems": [
            {"description": "chain rule", "outcome": "solved_with_hints", "skills": ["calc/3.1"], "hints": {"concept": 1}},
            {"description": "no skills", "outcome": "solved_independently", "skills": []},
        ]}}
        events = homework_events(report)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["outcome"], "hints")
        self.assertEqual(events[0]["kind"], "homework")


class ApiTest(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from python_backend import server
        from python_backend.progress_store import ProgressStore

        self.tmp = tempfile.TemporaryDirectory()
        self.server = server
        self._orig = (server.progress_store, server.learner_store)
        server.progress_store = ProgressStore(self.tmp.name)
        server.learner_store = LearnerStore(self.tmp.name + "/learners")
        self.client = TestClient(server.app)
        self.client.__enter__()  # lifespan: makes the first learner

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.server.progress_store, self.server.learner_store = self._orig
        self.tmp.cleanup()

    def auth(self):
        token = self.client.post("/api/parent/setup", json={"pin": "2468"}).json()["token"]
        return {"Authorization": f"Bearer {token}"}

    def test_learner_routes(self):
        c = self.client
        listed = c.get("/api/learners").json()
        self.assertEqual([p["name"] for p in listed["learners"]], ["Student"])
        self.assertEqual(c.post("/api/learners", json={"name": "Ava"}).status_code, 401)
        auth = self.auth()
        ava = c.post("/api/learners", json={"name": "Ava"}, headers=auth).json()
        self.assertEqual(c.put(f"/api/learners/{ava['id']}", json={"name": "Ava B"}, headers=auth).json()["name"], "Ava B")
        # The board saves preferences without the PIN, but nothing else.
        res = c.put(f"/api/learners/{ava['id']}/prefs", json={"avatar": "puffo", "name": "Hacker"}).json()
        self.assertEqual((res["avatar"], res["name"]), ("puffo", "Ava B"))
        self.server.learner_store.append(ava["id"], {"kind": "result", "skills": ["calc/2.1"], "outcome": "shown_steps"})
        self.assertEqual(c.get(f"/api/learners/{ava['id']}/mastery").status_code, 401)
        m = c.get(f"/api/learners/{ava['id']}/mastery", headers=auth).json()
        self.assertEqual([x["course"] for x in m["courses"]], ["calc"])
        unit2 = next(u for u in m["courses"][0]["units"] if u["number"] == 2)
        self.assertEqual(unit2["skills"][0]["state"], "working")
        hist = c.get(f"/api/learners/{ava['id']}/history", headers=auth).json()["events"]
        self.assertEqual(len(hist), 1)
        self.assertEqual(c.get(f"/api/learners/{ava['id']}/profile").status_code, 401)
        prof = c.get(f"/api/learners/{ava['id']}/profile", headers=auth).json()
        self.assertEqual((prof["learner"]["name"], prof["problems"], prof["topics"]["tried"]), ("Ava B", 1, 1))
        self.assertIn("prereqs", unit2["skills"][0])
        boards = c.get(f"/api/practice/catalog?learner={ava['id']}").json()
        self.assertEqual(next(i for i in boards["units"]["calc"]["items"] if i.get("unit") == "calc-2")["state"], "working")
        self.assertTrue(c.post(f"/api/learners/{ava['id']}/reset", headers=auth).json()["ok"])
        self.assertEqual(c.get(f"/api/learners/{ava['id']}/history", headers=auth).json()["events"], [])
        self.assertTrue(c.delete(f"/api/learners/{ava['id']}", headers=auth).json()["ok"])
        self.assertEqual(c.delete(f"/api/learners/{ava['id']}", headers=auth).status_code, 404)

    def test_skills_route(self):
        tree = self.client.get("/api/skills/calc").json()
        self.assertEqual(tree["skills"][0]["id"], "calc/1.1")
        self.assertEqual(self.client.get("/api/skills/nope").status_code, 404)


class SessionToolTest(StoreCase):
    def test_record_result_tool_through_the_session(self):
        import asyncio

        from python_backend.tutor_session import TutorSession

        class FakeLive:
            def __init__(self):
                self.tool_responses = []

            async def send_tool_response(self, function_responses):
                self.tool_responses.extend(function_responses)

            async def send_client_content(self, turns, turn_complete):
                pass

        sam = self.store.ensure_default("Sam")
        sent = []

        async def send(obj):
            sent.append(obj)

        relay = TutorSession(client_ws=None, send=send, learner=LearnerHistory(self.store, sam["id"]))
        relay.session = FakeLive()

        async def go():
            await relay.run_server_tools({"toolCall": {"functionCalls": [
                {"id": "c1", "name": "givePracticeProblem", "args": {"unit": "calc-3"}}]}})
            await relay.run_server_tools({"toolCall": {"functionCalls": [
                {"id": "c2", "name": "recordPracticeResult", "args": {"outcome": "alone"}}]}})

        asyncio.run(go())
        self.assertEqual([r["id"] for r in relay.session.tool_responses], ["c1", "c2"])
        self.assertIn("recordPracticeResult", relay.session.tool_responses[0]["response"]["note"])
        self.assertEqual(relay.session.tool_responses[1]["response"]["recorded"], "alone")
        self.assertEqual([e["kind"] for e in self.store.history(sam["id"])], ["served", "result"])
        # recordPracticeResult draws nothing
        self.assertEqual([m["type"] for m in sent], ["practice_board"])


if __name__ == "__main__":
    unittest.main()
