"""Parent progress reports: transcript recording, report build, storage, API."""
import asyncio
import json
import tempfile
import unittest
from contextlib import asynccontextmanager
from pathlib import Path

from python_backend.progress_report import build_progress_report, normalize_analysis
from python_backend.learners import LearnerStore
from python_backend.progress_store import ProgressStore
from python_backend.tutor_transcript import TutorTranscript


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def sample_transcript() -> TutorTranscript:
    clock = FakeClock()
    tr = TutorTranscript(clock=clock)
    tr.observe_server({"serverContent": {"outputTranscription": {"text": "Hi! What are "}}})
    tr.observe_server({"serverContent": {"outputTranscription": {"text": "you working on?"}}})
    tr.observe_server({"serverContent": {"turnComplete": True}})
    clock.now = 5
    tr.observe_server({"serverContent": {"inputTranscription": {"text": "2x plus 3 equals 7"}}})
    clock.now = 8
    tr.observe_server({"toolCall": {"functionCalls": [{"name": "lookAtPaper", "args": {}}]}})
    tr.observe_server({"toolCall": {"functionCalls": [
        {"name": "showOnBoard", "args": {"kind": "math", "content": "2x + 3 = 7", "caption": "start"}}]}})
    tr.observe_server({"serverContent": {"outputTranscription": {"text": "What could you do first?"}}})
    clock.now = 125
    tr.finish()
    return tr


ANALYSIS = {
    "subject": "Math",
    "topics": ["two-step equations"],
    "summary": "Solved one equation.",
    "problems": [{"description": "2x+3=7", "attempts": 2,
                  "hints": {"pointer": 1, "concept": "1", "bogus": 9},
                  "outcome": "solved_with_hints", "stuck_on": "subtracting 3"}],
    "independence": 140,
    "strengths": ["checked the answer"],
    "next_steps": ["a", "b", "c", "d"],
    "engagement": "loud",
}


class TranscriptTest(unittest.TestCase):
    def test_turns_and_stats(self):
        tr = sample_transcript()
        turns = tr.turns()
        self.assertEqual([t["role"] for t in turns], ["tutor", "student", "paper", "board", "tutor"])
        self.assertEqual(turns[0]["text"], "Hi! What are you working on?")
        self.assertEqual(turns[3]["content"], "2x + 3 = 7")
        stats = tr.stats()
        self.assertEqual(stats["duration_sec"], 125)
        self.assertEqual(stats["student_turns"], 1)
        self.assertEqual(stats["paper_looks"], 1)
        self.assertEqual(stats["board_writes"], 1)
        self.assertTrue(tr.has_student_activity())
        self.assertIn("BOARD [math]: 2x + 3 = 7 — start", tr.as_text())
        self.assertIn("[00:05] STUDENT: 2x plus 3 equals 7", tr.as_text())

    def test_time_in_other_windows(self):
        clock = FakeClock()
        tr = TutorTranscript(clock=clock)
        clock.now = 70
        tr.note_away(45)
        tr.note_away(0)  # ignored
        clock.now = 200
        tr.note_away(12)
        stats = tr.stats()
        self.assertEqual(stats["away_count"], 2)
        self.assertEqual(stats["away_sec"], 57)
        self.assertIn("[01:10] (student came back after 45 s in another window or tab)", tr.as_text())
        self.assertEqual(tr.turns()[0], {"t": 70, "role": "away", "seconds": 45})

    def test_no_student_speech(self):
        tr = TutorTranscript()
        tr.observe_server({"serverContent": {"outputTranscription": {"text": "Hello?"}}})
        self.assertFalse(tr.has_student_activity())


class ReportTest(unittest.TestCase):
    def test_normalize_clamps_and_drops(self):
        a = normalize_analysis(ANALYSIS)
        self.assertEqual(a["independence"], 100)
        self.assertEqual(a["problems"][0]["hints"], {"pointer": 1, "concept": 1, "example": 0, "breakdown": 0})
        self.assertEqual(len(a["next_steps"]), 3)
        self.assertEqual(a["engagement"], "")

    def test_build_with_model(self):
        prompts = []

        async def generate(prompt):
            prompts.append(prompt)
            return "```json\n" + json.dumps(ANALYSIS) + "\n```"

        report = asyncio.run(build_progress_report(sample_transcript(), generate, student="Sam"))
        self.assertIn("STUDENT: 2x plus 3 equals 7", prompts[0])
        self.assertEqual(report["student"], "Sam")
        self.assertEqual(report["analysis"]["hint_totals"]["pointer"], 1)
        self.assertIsNone(report["analysis_error"])

    def test_model_failure_keeps_stats(self):
        async def generate(prompt):
            return "sorry, no json"

        report = asyncio.run(build_progress_report(sample_transcript(), generate))
        self.assertIsNone(report["analysis"])
        self.assertTrue(report["analysis_error"])
        self.assertEqual(report["stats"]["student_turns"], 1)


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = ProgressStore(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_opt_in_needs_pin_and_toggle(self):
        self.assertFalse(self.store.reports_enabled())
        self.store.update_settings(enabled=True)
        self.assertFalse(self.store.reports_enabled())  # no PIN yet
        self.store.set_pin("1234")
        self.assertTrue(self.store.reports_enabled())
        self.assertTrue(self.store.check_pin("1234"))
        self.assertFalse(self.store.check_pin("4321"))
        with self.assertRaises(ValueError):
            self.store.set_pin("12")
        raw = Path(self.tmp.name, "settings.json").read_text()
        self.assertNotIn("1234", raw)

    def test_tokens_reset_on_pin_change(self):
        self.store.set_pin("1234")
        token = self.store.issue_token()
        self.assertTrue(self.store.token_valid(token))
        self.store.set_pin("5678")
        self.assertFalse(self.store.token_valid(token))

    def test_save_list_load_delete(self):
        async def run():
            r = await build_progress_report(sample_transcript(), None)
            await self.store.save(r)
            listed = await self.store.list()
            self.assertEqual(listed[0]["id"], r["id"])
            self.assertNotIn("transcript", listed[0])
            self.assertEqual((await self.store.load(r["id"]))["id"], r["id"])
            self.assertIsNone(await self.store.load("../settings"))
            self.assertTrue(await self.store.delete(r["id"]))
            self.assertEqual(await self.store.list(), [])

        asyncio.run(run())


class ApiTest(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from python_backend import server

        self.tmp = tempfile.TemporaryDirectory()
        self._orig = server.progress_store
        server.progress_store = ProgressStore(self.tmp.name)
        server.learner_store = LearnerStore(self.tmp.name + "/learners")
        self.server = server
        self.client = TestClient(server.app)

    def tearDown(self):
        self.server.progress_store = self._orig
        self.tmp.cleanup()

    def test_pin_flow(self):
        c = self.client
        self.assertEqual(c.get("/api/parent/status").json(), {"pin_set": False, "enabled": False})
        self.assertEqual(c.get("/api/parent/reports").status_code, 401)
        token = c.post("/api/parent/setup", json={"pin": "2468"}).json()["token"]
        self.assertEqual(c.post("/api/parent/setup", json={"pin": "1111"}).status_code, 409)
        auth = {"Authorization": f"Bearer {token}"}
        res = c.put("/api/parent/settings", json={"enabled": True, "student": "Sam"}, headers=auth)
        self.assertEqual(res.json(), {"enabled": True, "student": "Sam", "pin_set": True})
        self.assertEqual(c.get("/api/parent/reports", headers=auth).json(), {"reports": []})
        self.assertEqual(c.get("/api/parent/reports/abcdefabcdef", headers=auth).status_code, 404)
        self.assertEqual(c.post("/api/parent/login", json={"pin": "2468"}).status_code, 200)

    def test_report_scheduled_only_when_enabled(self):
        tr = sample_transcript()
        self.server._schedule_progress_report(tr)
        self.assertEqual(len(self.server._report_tasks), 0)

    def test_tutor_ws_session_saves_report(self):
        class FakeSession:
            def __init__(self):
                self.sent = asyncio.Event()

            async def send_client_content(self, **_):
                pass

            async def send_realtime_input(self, **_):
                pass

            async def receive(self):
                for msg in (
                    {"serverContent": {"inputTranscription": {"text": "I got x = 2"}}},
                    {"serverContent": {"outputTranscription": {"text": "How can you check it?"}}},
                    {"serverContent": {"turnComplete": True}},
                ):
                    yield msg
                await asyncio.sleep(3600)

        class FakeAgent:
            @asynccontextmanager
            async def tutor_session(self, **_kw):
                yield FakeSession()

            async def generate(self, model, prompt):
                return json.dumps(ANALYSIS)

        store = self.server.progress_store
        store.set_pin("2468")
        store.update_settings(enabled=True, student="Sam")
        orig_agent = self.server.agent
        self.server.agent = FakeAgent()
        try:
            with self.client.websocket_connect("/ws?mode=tutor") as ws:
                kinds = [json.loads(ws.receive_text())["type"] for _ in range(4)]
                self.assertEqual(kinds[0], "live_open")
            for _ in range(50):
                reports = asyncio.run(store.list())
                if reports:
                    break
                import time
                time.sleep(0.05)
        finally:
            self.server.agent = orig_agent
        self.assertEqual(len(reports), 1)
        full = asyncio.run(store.load(reports[0]["id"]))
        self.assertEqual(full["student"], "Sam")
        self.assertEqual(full["transcript"][0], {"t": full["transcript"][0]["t"], "role": "student", "text": "I got x = 2"})
        self.assertEqual(full["analysis"]["subject"], "Math")


class AgentGenerateTest(unittest.TestCase):
    """The report's model call (server._save_progress_report) goes through
    the live-model client's plain generate()."""

    def test_generate_returns_the_reply_text(self):
        from types import SimpleNamespace

        from python_backend import agent as agent_mod

        seen = []

        async def generate_content(*, model, contents):
            seen.append((model, contents))
            return SimpleNamespace(text="report json")

        a = agent_mod.GeminiLive("test-key")
        a.client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
        self.assertEqual(asyncio.run(a.generate("m", "p")), "report json")
        self.assertEqual(seen, [("m", "p")])


if __name__ == "__main__":
    unittest.main()
