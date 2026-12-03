"""Manim animations for a stuck student (animations.py + tutor_mode)."""
import asyncio
import inspect
import queue
import tempfile
import unittest
from pathlib import Path

from python_backend.animations import (
    AnimationStudio,
    RenderError,
    cache_key,
    check_scene_code,
    extract_code,
    failed_note,
    is_valid_key,
    scene_prompt,
    shown_text,
)
from python_backend.openai_realtime import gemini_tools_to_openai
from python_backend.tutor_mode import (
    ANIMATION_TOOL_NAME,
    build_tutor_system_instruction,
    build_tutor_tool_declarations,
)

GOOD = '''from manim import *
import numpy as np

class MathScene(Scene):
    def construct(self):
        self.camera.background_color = "#24412f"
        t = Text("Half of 8 is 4", font_size=40)
        self.play(Write(t))
        self.wait(2)
'''


class CodeCheckTest(unittest.TestCase):
    def test_plain_scene_passes(self):
        self.assertEqual(check_scene_code(GOOD, allow_latex=False), [])

    def test_blocks_escape_hatches(self):
        cases = {
            "import os": "import os",
            "from subprocess import run": "from subprocess import",
            "open('x', 'w')": "open is not allowed",
            "eval('1')": "eval is not allowed",
            "__import__('os')": "__import__ is not allowed",
            "t.__class__": "._",
            "np.save('x', np.zeros(2))": ".save is not allowed",
            "getattr(t, 'x')": "getattr is not allowed",
            "ImageMobject('/etc/passwd')": "ImageMobject is not allowed",
            "config.media_dir = '/'": "config is not allowed",
        }
        for line, problem in cases.items():
            code = GOOD + "        " + line + "\n" if not line.startswith(("import", "from")) else line + "\n" + GOOD
            problems = "; ".join(check_scene_code(code, allow_latex=True))
            self.assertIn(problem, problems, line)

    def test_needs_the_scene_class_and_valid_syntax(self):
        self.assertIn("no class MathScene", check_scene_code("from manim import *\n", allow_latex=True))
        self.assertTrue(check_scene_code("def (:", allow_latex=True)[0].startswith("syntax error"))

    def test_latex_only_when_installed(self):
        code = GOOD.replace('Text("Half of 8 is 4", font_size=40)', 'MathTex(r"\\frac{1}{2}")')
        self.assertEqual(check_scene_code(code, allow_latex=True), [])
        self.assertIn("needs LaTeX", check_scene_code(code, allow_latex=False)[0])
        numbered = GOOD + "        NumberLine(include_numbers=True)\n"
        self.assertIn("needs LaTeX", check_scene_code(numbered, allow_latex=False)[0])
        self.assertEqual(check_scene_code(GOOD + "        NumberLine(include_numbers=False)\n", allow_latex=False), [])

    def test_extract_code(self):
        self.assertEqual(extract_code("Here:\n```python\nx = 1\n```\nbye"), "x = 1")
        self.assertEqual(extract_code("x = 1"), "x = 1")


class PromptTest(unittest.TestCase):
    def test_scene_prompt_keeps_socratic_rule(self):
        p = scene_prompt("dividing fractions", "pizza slices", "3/4 ÷ 1/2 = 3/2", allow_latex=False)
        self.assertIn("never show its answer", p)
        self.assertIn("3/4 ÷ 1/2 = 3/2", p)
        self.assertIn("LaTeX is NOT installed", p)
        self.assertIn("MathScene", p)

    def test_tool_only_offered_when_available(self):
        names = lambda **kw: [fd.name for fd in build_tutor_tool_declarations(**kw)[0].function_declarations]  # noqa: E731
        self.assertNotIn(ANIMATION_TOOL_NAME, names())
        self.assertIn(ANIMATION_TOOL_NAME, names(animations=True))
        self.assertNotIn(ANIMATION_TOOL_NAME, build_tutor_system_instruction())
        text = build_tutor_system_instruction(animations=True)
        self.assertIn("struggling with the idea itself", text)
        self.assertIn("at least one hint on the board", text)
        self.assertIn("avoid", text)

    def test_openai_conversion(self):
        tools = gemini_tools_to_openai(build_tutor_tool_declarations(animations=True))
        anim = next(t for t in tools if t["name"] == ANIMATION_TOOL_NAME)
        self.assertEqual(sorted(anim["parameters"]["required"]), ["concept", "plan", "whyStuck"])

    def test_notes(self):
        self.assertIn("Do not give the answer", shown_text("x"))
        self.assertIn("do not reply", failed_note("x"))

    def test_server_passes_flag_to_both_providers(self):
        from python_backend import agent, server
        src = inspect.getsource(server)
        self.assertIn("build_tutor_system_instruction(animations=animations_on, learner_note=learner_note)", src)
        self.assertIn("animations=animations_on, voice=voice, learner_note=learner_note, model=live_model", src)
        self.assertIn("build_tutor_tool_declarations(animations=animations)", inspect.getsource(agent))


class StudioTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_key(self):
        a = cache_key("Dividing  Fractions", "", "", allow_latex=False)
        self.assertEqual(a, cache_key("dividing fractions", "", "", allow_latex=False))
        self.assertNotEqual(a, cache_key("dividing fractions", "", "", allow_latex=True))
        self.assertTrue(is_valid_key(a))
        self.assertFalse(is_valid_key("../etc/passwd"))

    def test_renders_once_then_caches_and_shares(self):
        async def run():
            writes, renders = [], []

            async def generate(prompt):
                writes.append(prompt)
                return "```python\n" + GOOD + "```"

            async def render(code, out):
                renders.append(code)
                await asyncio.sleep(0.01)
                out.write_bytes(b"mp4")

            studio = AnimationStudio(generate, render, out_dir=self.out)
            a, b = await asyncio.gather(studio.make("halves"), studio.make("halves"))
            self.assertTrue(a.ok and b.ok)
            self.assertEqual(len(renders), 1)  # second asker shared the job
            self.assertTrue(a.url.startswith("/api/animations/") and a.url.endswith(".mp4"))
            self.assertTrue((self.out / f"{a.key}.py").is_file())
            again = await studio.make("halves")
            self.assertTrue(again.cached)
            self.assertEqual(len(writes), 1)

        asyncio.run(run())

    def test_failed_render_is_fixed_once(self):
        async def run():
            prompts = []

            async def generate(prompt):
                prompts.append(prompt)
                return GOOD

            async def render(code, out):
                if len(prompts) == 1:
                    raise RenderError("NameError: name 'Foo' is not defined")
                out.write_bytes(b"mp4")

            result = await AnimationStudio(generate, render, out_dir=self.out).make("halves")
            self.assertTrue(result.ok)
            self.assertIn("NameError", prompts[1])

        asyncio.run(run())

    def test_bad_code_never_renders(self):
        async def run():
            renders = []

            async def generate(prompt):
                return GOOD + "        import os\n"

            async def render(code, out):
                renders.append(code)

            result = await AnimationStudio(generate, render, out_dir=self.out).make("halves")
            self.assertFalse(result.ok)
            self.assertIn("import os", result.error)
            self.assertEqual(renders, [])

        asyncio.run(run())


class AnimationSocketTest(unittest.TestCase):
    """explainWithAnimation over /ws?mode=tutor with a fake studio."""

    def setUp(self):
        import json
        from contextlib import asynccontextmanager
        from types import SimpleNamespace

        from fastapi.testclient import TestClient
        from python_backend import server
        from python_backend.learners import LearnerStore
        from python_backend.progress_store import ProgressStore

        self.json = json
        self.tmp = tempfile.TemporaryDirectory()
        self.server = server
        self._orig = (server.progress_store, server.agent, server.studio)
        server.progress_store = ProgressStore(self.tmp.name)
        server.learner_store = LearnerStore(self.tmp.name + "/learners")
        self.session = session = SimpleNamespace(texts=[], tool_responses=[])
        self.gate = None
        self.model_calls = model_calls = queue.Queue()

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

        self.flags = {}

        class FakeAgent:
            client = None

            @asynccontextmanager
            async def tutor_session(agent_self, **kw):
                self.flags = kw
                yield FakeSession()

        out = Path(self.tmp.name) / "anim"

        async def generate(prompt):
            return GOOD + ("# fail me\n" if "fail me" in prompt else "")

        async def render(code, path):
            await asyncio.sleep(0.2)
            if "fail me" in code:
                raise RenderError("boom")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"mp4data")

        server.agent = FakeAgent()
        server.studio = AnimationStudio(generate, render, out_dir=out)
        self.client = TestClient(server.app)

    def tearDown(self):
        self.server.progress_store, self.server.agent, self.server.studio = self._orig
        self.tmp.cleanup()

    def next_of(self, ws, kind):
        while True:
            msg = self.json.loads(ws.receive_text())
            if msg["type"] == kind:
                return msg

    def send(self, ws, obj):
        ws.send_text(self.json.dumps(obj))

    def wait_for(self, cond):
        import time
        for _ in range(200):
            if cond():
                return
            time.sleep(0.02)
        self.fail("timed out")

    def request(self, ws, call_id, concept):
        args = {"concept": concept, "plan": "cut a bar", "avoid": "8/2=4", "whyStuck": "two hints"}
        # The live model calls the tool; the server answers it itself.
        self.model_calls.put({"toolCall": {"functionCalls": [{"id": call_id, "name": ANIMATION_TOOL_NAME, "args": args}]}})

    def test_answers_at_once_then_plays_and_tells_the_tutor(self):
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            self.assertEqual(
                self.flags,
                {"animations": True, "voice": None, "learner_note": "", "model": self.server.DEFAULT_LIVE_MODEL},
            )
            self.request(ws, "a1", "halves")
            self.assertEqual(self.next_of(ws, "animation_status")["state"], "drawing")
            ready = self.next_of(ws, "animation_ready")
            fr = self.session.tool_responses[0]
            self.assertEqual((fr["id"], fr["response"]["status"]), ("a1", "drawing"))
            video = self.client.get(ready["url"])
            self.assertEqual((video.status_code, video.content), (200, b"mp4data"))
            self.send(ws, {"type": "animation_shown", "concept": "halves", "nudge": True})
            self.send(ws, {"type": "animation_shown", "concept": "halves", "nudge": False})
            self.wait_for(lambda: len(self.session.texts) >= 3)
        _kickoff, talk, note = self.session.texts[:3]
        self.assertTrue(talk[1] and "now playing" in talk[0])
        self.assertFalse(note[1])

    def test_one_at_a_time_and_failure_note(self):
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            self.request(ws, "a1", "fail me")
            self.request(ws, "a2", "halves")
            self.wait_for(lambda: len(self.session.tool_responses) >= 2)
            busy = self.session.tool_responses[1]["response"]
            self.assertFalse(busy["ok"])
            self.assertIn("already being drawn", busy["error"])
            failed = self.next_of(ws, "animation_status")
            failed = failed if failed["state"] == "failed" else self.next_of(ws, "animation_status")
            self.assertEqual(failed["error"], "boom")
            self.wait_for(lambda: len(self.session.texts) >= 2)
        note, reply = self.session.texts[1]
        self.assertIn("could not be drawn", note)
        self.assertFalse(reply)

    def test_404s(self):
        self.assertEqual(self.client.get("/api/animations/0123456789abcdef.mp4").status_code, 404)
        self.assertEqual(self.client.get("/api/animations/nothex.mp4").status_code, 404)


if __name__ == "__main__":
    unittest.main()


class ToolStatusTest(unittest.TestCase):
    """Debug panel 'Tools ready' list (/healthz tools)."""

    def setUp(self):
        from python_backend import server
        self.server = server
        self._orig = (server.agent, server.studio)

    def tearDown(self):
        self.server.agent, self.server.studio = self._orig

    def names(self, tools, ready):
        return [t["name"] for t in tools if t["ready"] is ready]

    def test_off_tools_say_why(self):
        from types import SimpleNamespace
        from unittest import mock
        self.server.agent = SimpleNamespace(client=object())
        self.server.studio = None
        # No manim and no rendered library videos (those would turn it on).
        with mock.patch("python_backend.animations.manim_command", return_value=None), \
                mock.patch("python_backend.animations.rendered_count", return_value=0):
            tools = self.server.tutor_tool_status()
        self.assertIn("showManipulative", self.names(tools, True))
        self.assertIn("page reader", self.names(tools, True))
        anim = next(t for t in tools if t["name"] == ANIMATION_TOOL_NAME)
        self.assertFalse(anim["ready"])
        self.assertIn("manim not installed", anim["note"])
        self.assertIn("explainWithAnimation OFF (manim not installed", self.server.tools_summary(tools))

    def test_ready_when_studio_runs(self):
        from types import SimpleNamespace
        self.server.agent = SimpleNamespace(client=object())
        self.server.studio = SimpleNamespace(allow_latex=False)
        tools = self.server.tutor_tool_status()
        self.assertIn(ANIMATION_TOOL_NAME, self.names(tools, True))
        self.assertEqual(self.names(tools, False), [])

    def test_no_key(self):
        self.server.agent = None
        self.server.studio = None
        tools = self.server.tutor_tool_status()
        off = {t["name"]: t["note"] for t in tools if not t["ready"]}
        self.assertEqual(
            off,
            {
                ANIMATION_TOOL_NAME: "no GEMINI_API_KEY",
                "animation prebuild": "needs explainWithAnimation",
                "page reader": "no GEMINI_API_KEY",
            },
        )
