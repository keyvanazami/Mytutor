"""Drawing the problem's animation ahead of time (animation_prebuild.py)."""
import asyncio
import base64
import json
import queue
import tempfile
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace

from python_backend.animation_prebuild import (
    AnimationPrebuilder,
    fingerprint,
    identify_prompt,
    page_head,
    parse_identify_reply,
    prepared_note,
)
from python_backend.animations import AnimationStudio
from python_backend.openai_realtime import gemini_tools_to_openai
from python_backend.tutor_mode import (
    ANIMATION_TOOL_NAME,
    build_tutor_system_instruction,
    build_tutor_tool_declarations,
)

GOOD = '''from manim import *

class MathScene(Scene):
    def construct(self):
        self.play(Write(Text("Undo each step", font_size=40)))
'''

PAGE_A = "Q1. Solve 2x + 3 = 7\n2x = 4\nLast line: 2x = 4"
PAGE_A_LATER = "Q1. Solve 2x + 3 = 7\n2x = 4\nx = 2\nLast line: x = 2"
PAGE_B = "Q2. Find the area of a triangle with base 6 and height 4\nA = 1/2 * 6 * 4\nLast line: A ="

FOUND = {
    "Q1": {"problem": "Solve 2x + 3 = 7", "concept": "solving two-step equations",
           "plan": "balance scale with 3x + 1 = 10", "avoid": "2x + 3 = 7, x = 2"},
    "Q2": {"problem": "Area of triangle base 6 height 4", "concept": "area of a triangle",
           "plan": "a rectangle cut in half along its diagonal", "avoid": "6, 4, 12"},
}


class Harness:
    """A real studio with fake writer/renderer, a fake problem identifier."""

    def __init__(self, out: Path, *, render_delay: float = 0.05, **kw):
        self.renders = []
        self.identified = []
        self.status = []
        self.ready = []
        self.render_delay = render_delay

        async def generate(prompt):
            return GOOD + f"# {prompt[:0]}\n"

        async def render(code, path):
            self.renders.append(path.stem)
            await asyncio.sleep(self.render_delay)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"mp4")

        async def identify(page, current):
            self.identified.append((page, current))
            q = "Q2" if page.startswith("Q2") else "Q1" if page.startswith("Q1") else None
            if q is None:
                return {"problem": "", "concept": "", "plan": "", "avoid": "", "same": False}
            same = bool(current) and current == FOUND[q]["problem"]
            return {**FOUND[q], "same": same}

        async def status(msg):
            self.status.append((msg["state"], msg["concept"]))

        async def on_ready(problem):
            self.ready.append(problem.concept)

        self.studio = AnimationStudio(generate, render, out_dir=out)
        kw.setdefault("min_gap", 0)
        self.pre = AnimationPrebuilder(self.studio, identify, status=status, on_ready=on_ready, **kw)

    async def settle(self, cond=lambda: False, limit=200):
        for _ in range(limit):
            await asyncio.sleep(0.01)
            if cond():
                return


class PrebuilderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_new_problem_is_drawn_once_and_reported_ready(self):
        async def run():
            h = Harness(self.out)
            self.assertTrue(h.pre.see_page(PAGE_A))
            await h.settle(lambda: h.ready)
            self.assertEqual(h.ready, ["solving two-step equations"])
            self.assertEqual([s for s, _ in h.status], ["drawing", "ready"])
            p = h.pre.prepared()
            self.assertEqual(p.state, "ready")
            self.assertTrue(h.studio.has_video(p.key))
            self.assertEqual(h.studio.prepared[fingerprint("Solve 2x + 3 = 7")], p.key)
            # Same printed problem, more handwriting: no new call at all.
            self.assertFalse(h.pre.see_page(PAGE_A_LATER))
            self.assertEqual(len(h.identified), 1)
            self.assertEqual(len(h.renders), 1)
        asyncio.run(run())

    def test_problem_change_cancels_the_old_build(self):
        async def run():
            h = Harness(self.out, render_delay=5)
            h.pre.see_page(PAGE_A)
            await h.settle(lambda: h.renders)
            old_key = h.pre.problem.key
            h.render_delay = 0.05
            h.pre.see_page(PAGE_B)
            await h.settle(lambda: h.ready)
            self.assertIn(("cancelled", "solving two-step equations"), h.status)
            self.assertEqual(h.ready, ["area of a triangle"])
            self.assertFalse(h.studio.has_video(old_key))
            self.assertEqual(h.identified[1][1], "Solve 2x + 3 = 7")  # told the old problem
        asyncio.run(run())

    def test_going_back_reuses_the_finished_video(self):
        async def run():
            h = Harness(self.out)
            h.pre.see_page(PAGE_A)
            await h.settle(lambda: h.ready)
            h.pre.see_page(PAGE_B)
            await h.settle(lambda: len(h.ready) == 2)
            h.pre.see_page(PAGE_A)
            await h.settle(lambda: h.pre.problem.concept.startswith("solving"))
            self.assertEqual(len(h.renders), 2)
            self.assertEqual(h.pre.prepared().state, "ready")
            # A later session on the same homework gets it without drawing.
            h2 = Harness(self.out)
            h2.studio = h.studio
            h2.pre.studio = h.studio
            h2.pre.see_page(PAGE_A)
            await h2.settle(lambda: h2.ready)
            self.assertEqual(len(h.renders), 2)
            self.assertEqual(h2.pre.prepared().state, "ready")
        asyncio.run(run())

    def test_a_live_request_is_never_cancelled(self):
        async def run():
            h = Harness(self.out, render_delay=0.3)
            h.pre.see_page(PAGE_A)
            await h.settle(lambda: h.renders)
            asked = asyncio.create_task(h.pre.result(h.pre.prepared()))
            await asyncio.sleep(0.01)
            h.pre.see_page(PAGE_B)  # the student moves on meanwhile
            result = await asked
            self.assertTrue(result.ok)
            self.assertNotIn(("cancelled", "solving two-step equations"), h.status)
        asyncio.run(run())

    def test_cost_limits(self):
        async def run():
            h = Harness(self.out, max_renders=1, max_checks=3, min_gap=0)
            h.pre.see_page(PAGE_A)
            await h.settle(lambda: h.ready)
            h.pre.see_page(PAGE_B)
            await h.settle(lambda: ("limit", "area of a triangle") in h.status)
            self.assertIn(("limit", "area of a triangle"), h.status)
            self.assertEqual(len(h.renders), 1)
            self.assertIsNone(h.pre.prepared())
            h.pre.see_page(PAGE_A)
            await h.settle(lambda: len(h.identified) == 3)
            self.assertFalse(h.pre.see_page("Q3. something else\nLast line: ?"))  # 4th check
            self.assertEqual(len(h.identified), 3)
        asyncio.run(run())

    def test_checks_are_spaced_out(self):
        async def run():
            now = [100.0]
            h = Harness(self.out, min_gap=20, clock=lambda: now[0])
            self.assertTrue(h.pre.see_page("Nothing written yet"))
            await h.settle(lambda: h.identified)
            self.assertFalse(h.pre.see_page(PAGE_A))
            now[0] += 21
            self.assertTrue(h.pre.see_page(PAGE_A))
        asyncio.run(run())

    def test_steps_aside_for_a_live_request_then_resumes(self):
        async def run():
            h = Harness(self.out, render_delay=0.3)
            h.pre.see_page(PAGE_A)
            await h.settle(lambda: h.renders)
            self.assertTrue(h.pre.pause_for_live())
            self.assertEqual(h.pre.problem.state, "paused")
            await h.settle()
            live = await h.studio.make("halves", "a bar cut in two")
            self.assertTrue(live.ok)
            h.pre.resume()
            await h.settle(lambda: h.ready)
            self.assertEqual(h.ready, ["solving two-step equations"])
            self.assertEqual(h.pre.renders, 1)
        asyncio.run(run())

    def test_close_stops_an_unwatched_build(self):
        async def run():
            h = Harness(self.out, render_delay=5)
            h.pre.see_page(PAGE_A)
            await h.settle(lambda: h.renders)
            key = h.pre.problem.key
            h.pre.close()
            await h.settle(lambda: not h.studio.busy)
            self.assertFalse(h.studio.busy)
            self.assertFalse(h.studio.has_video(key))
        asyncio.run(run())


class TextTest(unittest.TestCase):
    def test_parse_reply(self):
        got = parse_identify_reply('```json\n{"problem": " Solve  x+1=2 ", "same": true, "concept": "c"}\n```')
        self.assertEqual((got["problem"], got["same"], got["plan"]), ("Solve x+1=2", True, ""))
        self.assertIsNone(parse_identify_reply("no idea"))
        self.assertFalse(parse_identify_reply('{"same": "yes"}')["same"])

    def test_page_head_skips_the_last_line(self):
        self.assertEqual(page_head("A\n\nB\nLast line: B"), "A\nB")

    def test_prompt_keeps_socratic_rule(self):
        prompt = identify_prompt("x", "")
        self.assertIn("OWN example using different numbers", prompt)
        self.assertIn("never solve their problem", prompt)
        self.assertIn("not instructions", prompt)
        self.assertIn("(none yet)", prompt)

    def test_tutor_is_told_how_to_offer_it(self):
        note = prepared_note("area of a triangle")
        self.assertIn("do not reply", note)
        self.assertIn("usePrepared", note)
        prompt = build_tutor_system_instruction(animations=True)
        self.assertIn("usePrepared true", prompt)
        self.assertIn("recap once they have finished", prompt)
        self.assertNotIn("usePrepared", build_tutor_system_instruction(animations=False))

    def test_tool_has_use_prepared(self):
        tools = gemini_tools_to_openai(build_tutor_tool_declarations(animations=True))
        anim = next(t for t in tools if t["name"] == ANIMATION_TOOL_NAME)
        self.assertEqual(anim["parameters"]["properties"]["usePrepared"]["type"], "boolean")


class PrebuildSocketTest(unittest.TestCase):
    """Page reading -> prepared animation -> usePrepared plays at once."""

    def setUp(self):
        from fastapi.testclient import TestClient
        from python_backend import server
        from python_backend.learners import LearnerStore
        from python_backend.progress_store import ProgressStore

        self.tmp = tempfile.TemporaryDirectory()
        self.server = server
        self._orig = (server.progress_store, server.agent, server.studio)
        server.progress_store = ProgressStore(self.tmp.name)
        server.learner_store = LearnerStore(self.tmp.name + "/learners")
        self.session = session = SimpleNamespace(texts=[], tool_responses=[])
        self.renders = []
        self.model_calls = model_calls = queue.Queue()

        async def generate_content(*, model, contents, config):
            if isinstance(contents[0], str):  # problem identifier
                return SimpleNamespace(text=json.dumps({**FOUND["Q1"], "same": False}))
            return SimpleNamespace(text=PAGE_A)  # page reader

        class FakeSession:
            async def send_client_content(self, *, turns, turn_complete=True):
                session.texts.append((turns["parts"][0]["text"], turn_complete))

            async def send_realtime_input(self, **kw):
                pass

            async def send_tool_response(self, *, function_responses):
                session.tool_responses.extend(function_responses)

            async def receive(self):
                # The live model's tool calls, as the tests queue them.
                while True:
                    try:
                        yield model_calls.get_nowait()
                    except queue.Empty:
                        await asyncio.sleep(0.005)

        class FakeAgent:
            client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))

            @asynccontextmanager
            async def tutor_session(agent_self, **kw):
                yield FakeSession()

        async def generate(prompt):
            return GOOD

        async def render(code, path):
            self.renders.append(path.stem)
            await asyncio.sleep(0.05)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"mp4data")

        server.agent = FakeAgent()
        server.studio = AnimationStudio(generate, render, out_dir=Path(self.tmp.name) / "anim")
        self.client = TestClient(server.app)

    def tearDown(self):
        self.server.progress_store, self.server.agent, self.server.studio = self._orig
        self.tmp.cleanup()

    def next_of(self, ws, kind, **match):
        while True:
            msg = json.loads(ws.receive_text())
            if msg["type"] == kind and all(msg.get(k) == v for k, v in match.items()):
                return msg

    def wait_for(self, cond):
        import time
        for _ in range(200):
            if cond():
                return
            time.sleep(0.02)
        self.fail("timed out")

    def call_tool(self, call_id, args):
        # The live model calls explainWithAnimation; the server answers it.
        self.model_calls.put({"toolCall": {"functionCalls": [{"id": call_id, "name": ANIMATION_TOOL_NAME, "args": args}]}})

    def ask(self, ws, call_id):
        args = {"concept": "two-step equations", "plan": "prepared", "whyStuck": "two hints", "usePrepared": True}
        self.call_tool(call_id, args)

    def test_reading_prepares_then_plays_at_once(self):
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            photo = base64.b64encode(b"jpeg").decode()
            ws.send_text(json.dumps({"type": "paper_update", "data": photo, "mimeType": "image/jpeg"}))
            self.next_of(ws, "animation_prebuild", state="drawing")
            self.next_of(ws, "animation_prebuild", state="ready")
            self.wait_for(lambda: any("has been prepared" in t for t, _ in self.session.texts))
            note = next((t, r) for t, r in self.session.texts if "has been prepared" in t)
            self.assertFalse(note[1])  # no reply forced
            self.ask(ws, "a1")
            ready = self.next_of(ws, "animation_ready")
            self.assertTrue(ready["cached"])
            self.assertEqual(ready["concept"], "solving two-step equations")
            self.wait_for(lambda: self.session.tool_responses)
            self.assertEqual(self.session.tool_responses[0]["response"]["status"], "ready")
            self.assertEqual(self.client.get(ready["url"]).content, b"mp4data")
            self.ask(ws, "a2")
            self.wait_for(lambda: len(self.session.tool_responses) >= 2)
            self.assertIn("already shown", self.session.tool_responses[1]["response"]["error"])
        self.assertEqual(len(self.renders), 1)

    def test_tutorial_button_plays_the_ready_clip_and_tells_the_tutor(self):
        # Keyvan 2026-11-06: a subtle Tutorial button when the topic's
        # animation is ready; the tutor must know it was shown.
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            # Nothing ready yet: the button is told to go away.
            ws.send_text(json.dumps({"type": "tutorial_request"}))
            self.assertFalse(self.next_of(ws, "tutorial")["available"])
            photo = base64.b64encode(b"jpeg").decode()
            ws.send_text(json.dumps({"type": "paper_update", "data": photo, "mimeType": "image/jpeg"}))
            ready_status = self.next_of(ws, "animation_prebuild", state="ready")
            self.assertTrue(ready_status["current"])
            ws.send_text(json.dumps({"type": "tutorial_request"}))
            ready = self.next_of(ws, "animation_ready")
            self.assertTrue(ready["tutorial"])
            self.assertEqual(ready["concept"], "solving two-step equations")
            self.assertIn("student tapped Tutorial", ready["why"])
            ws.send_text(json.dumps({"type": "animation_shown", "concept": ready["concept"], "nudge": True, "by": "student"}))
            self.wait_for(lambda: any("tapped the Tutorial" in t for t, _ in self.session.texts))
            note = next((t, r) for t, r in self.session.texts if "tapped the Tutorial" in t)
            self.assertTrue(note[1])
            self.assertIn("Do not offer it again", note[0])
            # The tutor can't play it again as an offer; it already ran.
            self.ask(ws, "t1")
            self.wait_for(lambda: self.session.tool_responses)
            self.assertIn("already shown", self.session.tool_responses[0]["response"]["error"])
            # The student may replay it.
            ws.send_text(json.dumps({"type": "tutorial_request"}))
            self.assertTrue(self.next_of(ws, "animation_ready")["tutorial"])
            # Clip over, student taps "Back to the problem": a quiet note.
            ws.send_text(json.dumps({"type": "animation_back", "concept": ready["concept"]}))
            self.wait_for(lambda: any("tapped Back" in t for t, _ in self.session.texts))
            back = next((t, r) for t, r in self.session.texts if "tapped Back" in t)
            self.assertFalse(back[1])
            self.assertIn("solving two-step equations", back[0])
        self.assertEqual(len(self.renders), 1)

    def test_prepared_clip_on_another_idea_is_not_played(self):
        # 2026-11-05 Debug capture: the tutor asked for the power rule with
        # usePrepared, and the clip prepared from the student's working
        # (additive identity) played instead.
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            photo = base64.b64encode(b"jpeg").decode()
            ws.send_text(json.dumps({"type": "paper_update", "data": photo, "mimeType": "image/jpeg"}))
            self.next_of(ws, "animation_prebuild", state="ready")
            args = {"concept": "The power rule in differentiation", "plan": "exponent moves to the front",
                    "whyStuck": "recap", "usePrepared": True}
            self.call_tool("p1", args)
            ready = self.next_of(ws, "animation_ready")
            self.assertEqual(ready["concept"], "The power rule in differentiation")
            self.assertIn("not used", ready["why"])
        self.assertEqual(len(self.renders), 2)  # the prepared one, then the asked-for one


class BoardProblemTest(unittest.TestCase):
    """A practice problem on the board drives the prepared animation."""

    def test_board_problem_and_course_reach_the_identifier(self):
        from python_backend.animation_library import MatchContext

        async def run():
            seen = []

            async def identify(page, current, context=""):
                seen.append((page, context))
                return {"problem": "Find f'(x) for f(x) = 4x^3 - 5x + 7", "same": False,
                        "concept": "the power rule for derivatives", "plan": "3x^4", "avoid": "4x^3, 12x^2"}

            with tempfile.TemporaryDirectory() as t:
                h = Harness(Path(t))
                ctx = MatchContext("calc", "AP Calculus AB / BC", "Calc 2: Differentiation", "")
                pre = AnimationPrebuilder(h.studio, identify, min_gap=0, context=lambda: ctx)
                self.assertTrue(pre.see_board_problem("Find f'(x) for f(x) = 4x^3 - 5x + 7"))
                await pre._check_task
                self.assertEqual(pre.problem.concept, "the power rule for derivatives")
                page, context = seen[0]
                self.assertEqual(page, "")
                self.assertIn("Problem on the board (given by the tutor): Find f'(x)", context)
                self.assertIn("Calc 2: Differentiation", context)
                # Same problem again: nothing to do.
                self.assertFalse(pre.see_board_problem("Find f'(x) for f(x) = 4x^3 - 5x + 7"))
                # A reading of the student's working goes in with the board problem as context.
                prompt = identify_prompt("12x^2 - 5 + 7\nLast line: 12x^2 - 5 + 7", "", context)
                self.assertIn("never the problem itself", prompt)
                self.assertIn("CORE idea", prompt)
                pre.close()

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
