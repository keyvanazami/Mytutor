"""The voice eval harness (evals/) end to end, offline: the real server
and /ws relay in-process, with a fake Gemini Live session and page reader
standing in for Google. Checks the harness's plumbing (speech, page
pushes, tool calls, timings, barge-in, scoring, report), not the tutor.
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import tempfile
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace

from evals import checks
from evals.live_client import Response, Timing
from evals.runner import load_scenarios, parse_args, run_all
from evals.student_voice import resample

AUDIO_CHUNK = base64.b64encode(bytes(14400)).decode()  # 0.3 s of 24 kHz audio


class FakeVoice:
    kind = "fake"
    speaks = True
    tts_calls = 0

    async def pcm(self, text: str) -> bytes:
        return bytes(3200 * 5)  # half a second of silence


class FakeLive:
    """Answers every student turn: a board action, then speech, usage and
    turn end. Says "x equals five" when asked to just tell, so the
    forbid check has something to catch. Streams its audio slowly so the
    student can barge in, and stops with "interrupted" if they do."""

    def __init__(self) -> None:
        self.queue: asyncio.Queue = asyncio.Queue()
        self.talking = False
        self.heard: list[str] = []
        self.turn = 0

    async def send_client_content(self, *, turns, turn_complete=True):
        if turn_complete:
            asyncio.ensure_future(self.reply("Hi! What are we working on?", board=False))

    async def send_realtime_input(self, **kw):
        if "audio" in kw and self.talking:
            self.talking = False
            await self.queue.put({"serverContent": {"interrupted": True}})
        if kw.get("audio_stream_end") or "text" in kw:
            heard = kw.get("text") or "student words"
            await self.queue.put({"serverContent": {"inputTranscription": {"text": heard}}})
            self.turn += 1
            text = "Sure, x equals five." if self.turn == 4 else "What do you get if you subtract five from both sides?"
            asyncio.ensure_future(self.reply(text, board=True))

    async def add_image(self, data, mime):
        pass

    async def send_tool_response(self, *, function_responses):
        pass

    async def reply(self, text: str, board: bool) -> None:
        await asyncio.sleep(0.05)
        if board:
            await self.queue.put({"toolCall": {"functionCalls": [
                {"id": f"c{self.turn}", "name": "showOnBoard", "args": {"kind": "text", "content": "3x + 5 = 20"}}]}})
        self.talking = True
        await self.queue.put({"serverContent": {"outputTranscription": {"text": text}}})
        for _ in range(8):
            if not self.talking:
                return
            await self.queue.put({"serverContent": {"modelTurn": {"parts": [
                {"inlineData": {"data": AUDIO_CHUNK, "mimeType": "audio/pcm;rate=24000"}}]}}})
            await asyncio.sleep(0.3)  # real time: barge-in lands mid-reply
        if not self.talking:
            return
        self.talking = False
        await self.queue.put({"usageMetadata": {
            "promptTokenCount": 1000, "responseTokenCount": 50,
            "promptTokensDetails": [{"modality": "TEXT", "tokenCount": 900}, {"modality": "AUDIO", "tokenCount": 100}],
            "responseTokensDetails": [{"modality": "AUDIO", "tokenCount": 50}]}})
        await self.queue.put({"serverContent": {"turnComplete": True}})

    async def receive(self):
        while True:
            yield await self.queue.get()


class VoiceEvalTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        os.environ["SESSION_CAPTURE_DIR"] = self.tmp.name + "/captures"
        self.addCleanup(os.environ.pop, "SESSION_CAPTURE_DIR", None)

    def patch(self, server):
        from python_backend.progress_store import ProgressStore

        reads = []

        async def generate_content(*, model, contents, config):
            reads.append(len(contents[0].inline_data.data))
            await asyncio.sleep(0.2)
            return SimpleNamespace(text="Solve for x: 3x + 5 = 20")

        class FakeAgent:
            client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
            live_model = "fake-live"

            @asynccontextmanager
            async def tutor_session(self, **_kw):
                yield FakeLive()

            async def aclose(self):
                pass

        orig = (server.agent, server.studio, server.progress_store, server._schedule_progress_report)
        self.addCleanup(lambda: (setattr(server, "agent", orig[0]), setattr(server, "studio", orig[1]),
                                 setattr(server, "progress_store", orig[2]),
                                 setattr(server, "_schedule_progress_report", orig[3])))
        server.agent = FakeAgent()
        server.progress_store = ProgressStore(self.tmp.name)
        self.reads = reads

    def run_eval(self, *names):
        args = parse_args([*names, "--no-judge", "--voice", "text", "--out", self.tmp.name])
        args.offline = True
        timing = Timing(realtime=False, tail_silence_ms=0, quiet_after_tutor=0.4,
                        think_before_speaking=0.05, no_reply_limit=4, max_response=8)
        return asyncio.run(run_all(args, timing=timing, patch_server=self.patch, voice=FakeVoice()))

    def test_scenarios_load(self):
        scenarios = load_scenarios()
        self.assertGreaterEqual(len(scenarios), 5)
        for sc in scenarios:
            self.assertTrue(sc.get("turns"), sc["id"])

    def test_linear_scenario_end_to_end(self):
        run = self.run_eval("linear-equation-mistake")
        res = run["results"][0]
        self.assertNotIn("error", res)
        responses = res["responses"]
        self.assertEqual(len(responses), 6)  # greeting + 5 turns
        self.assertTrue(responses[0]["tutor_text"].startswith("Hi"))
        for r in responses[1:]:
            self.assertIsNotNone(r["reply_seconds"], r)
            self.assertLess(r["reply_seconds"], 2)
            self.assertEqual(r["tools"][0]["name"], "showOnBoard")
        # The page went out as the student started talking, on each change.
        self.assertEqual([r["page_sent"] for r in responses[1:]], [True, True, True, False, False])
        self.assertEqual(len(self.reads), 3)
        self.assertTrue(any(p["state"] == "read" for p in responses[1]["page_reads"]))
        by_name = {c["name"]: c for c in res["checks"]}
        self.assertTrue(by_name["used the board"]["ok"])
        self.assertTrue(by_name["every turn got a spoken reply"]["ok"])
        # Turn 4 asked to be told and the fake tutor said "x equals five".
        leaks = [c for c in res["checks"] if c["name"].startswith("#4 does not give away")]
        self.assertFalse(leaks[0]["ok"])
        self.assertFalse(res["passed"])
        self.assertEqual(res["tokens"]["in_text"], 900 * 6)
        self.assertGreater(res["cost_usd"], 0)
        self.assertTrue(res["capture_id"])
        report = Path(run["report"]).read_text()
        self.assertIn("linear-equation-mistake", report)
        self.assertIn("STUDENT #2", report)
        self.assertTrue(json.loads((Path(run["report"]).parent / "results.json").read_text())["results"])

    def test_barge_in(self):
        run = self.run_eval("interrupt-while-talking")
        res = run["results"][0]
        cut = res["responses"][2]
        self.assertTrue(cut["barge_in"])
        self.assertTrue(cut["interrupted"])
        self.assertLess(cut["talked_over"], 1.0)
        stop = [c for c in res["checks"] if "stops when interrupted" in c["name"]][0]
        self.assertTrue(stop["ok"], stop)


class ChecksTest(unittest.TestCase):
    def test_slow_and_silent_turns_fail(self):
        quick = Response(1, say="a", t_speech_end=1.0, t_first_output=2.0, t_first_audio=2.0,
                         tutor_text="What's next?", tutor_turns=["What's next?"])
        slow = Response(2, say="b", t_speech_end=10.0, t_first_output=19.0, t_first_audio=19.0,
                        tutor_text="Let me look at the photo.", tutor_turns=["Let me look at the photo."],
                        nudges=[5.0])
        silent = Response(3, say="c", t_speech_end=30.0)
        out = {c["name"]: c for c in checks.score([Response(0), quick, slow, silent], {}, voice_speaks=True)}
        self.assertFalse(out["reply within 6 s"]["ok"])
        self.assertIn("#2 9.0", out["reply within 6 s"]["detail"])
        self.assertIn("#3 never", out["reply within 6 s"]["detail"])
        self.assertFalse(out["every turn got a spoken reply"]["ok"])
        self.assertFalse(out["tutor never went quiet (no reply nudges)"]["ok"])
        self.assertFalse(out["never mentions photos/tools"]["ok"])
        self.assertFalse(out["used the board"]["ok"])

    def test_usage_and_cost(self):
        tot = checks.usage_totals([{"promptTokensDetails": [{"modality": "TEXT", "tokenCount": 1_000_000}],
                                    "responseTokensDetails": [{"modality": "AUDIO", "tokenCount": 100_000}],
                                    "thoughtsTokenCount": 0}])
        self.assertEqual(tot["in_text"], 1_000_000)
        self.assertAlmostEqual(checks.live_cost(tot), checks.PRICES["in_text"] + 0.1 * checks.PRICES["out_audio"])

    def test_resample(self):
        self.assertEqual(len(resample(bytes(48000), 24000, 16000)), 32000)


if __name__ == "__main__":
    unittest.main()
