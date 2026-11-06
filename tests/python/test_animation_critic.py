"""The critic that reviews new animations, and its one revision (animation_critic.py)."""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from python_backend.animation_critic import (
    Critique,
    critic_label,
    critic_prompt,
    parse_critique,
    review,
    revise_prompt,
)
from python_backend.animation_prebuild import AnimationPrebuilder
from python_backend.animations import AnimationStudio, RenderError

GOOD = '''from manim import *

class MathScene(Scene):
    def construct(self):
        self.play(Write(Text("Half of 8 is 4", font_size=40)))'''
FIXED = GOOD.replace("Half of 8 is 4", "Half of 10 is 5")


class ParseTest(unittest.TestCase):
    def test_major_issue_means_revise(self):
        c = parse_critique(json.dumps({"verdict": "revise", "major": ["labels overlap in step 2"], "minor": ["slow"]}))
        self.assertTrue(c.needs_revision)
        self.assertEqual(c.major, ["labels overlap in step 2"])
        self.assertEqual(c.minor, ["slow"])

    def test_lists_decide_not_the_word(self):
        self.assertFalse(parse_critique('{"verdict": "revise", "major": [], "minor": ["colors"]}').needs_revision)
        self.assertTrue(parse_critique('{"verdict": "pass", "major": ["wrong sign in step 3"]}').needs_revision)

    def test_minor_only_passes(self):
        c = parse_critique('```json\n{"verdict": "pass", "minor": ["a bit fast"], "summary": "halves"}\n```')
        self.assertEqual(c.verdict, "pass")
        self.assertFalse(c.needs_revision)
        self.assertEqual(c.summary, "halves")

    def test_garbage_is_an_error_that_passes(self):
        c = parse_critique("I liked it")
        self.assertEqual(c.verdict, "error")
        self.assertFalse(c.needs_revision)

    def test_prompts(self):
        p = critic_prompt("halving", "a pizza cut in two", "8, 4", GOOD)
        for part in ("halving", "a pizza cut in two", "8, 4", "MathScene", "MAJOR", "MINOR"):
            self.assertIn(part, p)
        r = revise_prompt("ORIGINAL", GOOD, Critique("revise", ["text off screen"]))
        self.assertTrue(r.startswith("ORIGINAL"))
        self.assertIn("text off screen", r)
        self.assertIn("Half of 8 is 4", r)

    def test_labels(self):
        self.assertEqual(critic_label(None), "")
        self.assertEqual(critic_label({"verdict": "pass", "major": [], "minor": []}), "critic: pass")
        self.assertIn("1 minor", critic_label({"verdict": "pass", "major": [], "minor": ["slow"]}))
        rev = critic_label({"verdict": "revise", "major": ["overlap"], "minor": []}, revised=True)
        self.assertIn("1 major (overlap)", rev)
        self.assertIn("re-rendered once", rev)
        self.assertIn("first version kept", critic_label({"verdict": "revise", "major": ["x"]}, revised=False))
        self.assertIn("critic failed", critic_label({"verdict": "error", "error": "timeout"}))

    def test_review_never_raises(self):
        async def boom(*a):
            raise RuntimeError("quota")

        async def slow(*a):
            await asyncio.sleep(1)

        c = asyncio.run(review(boom, Path("x.mp4"), "c", "", "", GOOD))
        self.assertEqual((c.verdict, c.error), ("error", "quota"))
        c = asyncio.run(review(slow, Path("x.mp4"), "c", "", "", GOOD, timeout=0.01))
        self.assertEqual(c.verdict, "error")
        self.assertIn("no verdict", c.error)


class Rig:
    """A studio with fake writer, renderer and critic."""

    def __init__(self, out: Path, verdicts, *, fail_revision_render=False, revision_code=FIXED, **kw):
        self.prompts, self.renders, self.reviews = [], [], []
        verdicts = list(verdicts)

        async def generate(prompt):
            self.prompts.append(prompt)
            return revision_code if "reviewer who watched" in prompt else GOOD

        async def render(code, path):
            self.renders.append((code, path.name))
            if fail_revision_render and code == revision_code:
                raise RenderError("boom")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(code.encode())

        async def critic(video, concept, plan, avoid, code):
            self.reviews.append((Path(video).read_bytes().decode(), concept, avoid))
            return verdicts.pop(0)

        self.studio = AnimationStudio(generate, render, out_dir=out, critic=critic, **kw)


class StudioCriticTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, rig, **kw):
        return asyncio.run(rig.studio.make("halving", "a pizza", "8, 4", **kw))

    def test_pass_keeps_the_clip_and_records_the_verdict(self):
        rig = Rig(self.out, [Critique("pass", minor=["slow"])])
        result = self.make(rig, background=True)
        self.assertTrue(result.ok)
        self.assertEqual(len(rig.renders), 1)
        self.assertEqual(rig.reviews[0], (GOOD, "halving", "8, 4"))
        self.assertFalse(result.revised)
        self.assertEqual(result.critic["verdict"], "pass")
        self.assertIn("critic: pass", result.critic_text)
        clip = rig.studio.store.get(result.key)
        self.assertEqual(clip.critic["minor"], ["slow"])
        self.assertFalse(clip.revised)

    def test_major_issue_gets_exactly_one_revision(self):
        rig = Rig(self.out, [Critique("revise", ["labels overlap"])])
        result = self.make(rig, background=True)
        self.assertTrue(result.ok and result.revised)
        self.assertEqual(len(rig.reviews), 1)  # the revision is not reviewed again
        self.assertEqual(len(rig.renders), 2)
        self.assertIn("labels overlap", rig.prompts[-1])
        video = rig.studio.video_path(result.key)
        self.assertEqual(video.read_text(), FIXED)
        self.assertFalse(video.with_name(f"{result.key}.rev.mp4").exists())
        self.assertEqual((self.out / f"{result.key}.py").read_text(), FIXED)
        clip = rig.studio.store.get(result.key)
        self.assertTrue(clip.revised)
        self.assertEqual(clip.critic["major"], ["labels overlap"])
        self.assertIn("re-rendered once", rig.studio.critic_text(result.key))

    def test_failed_revision_keeps_the_first_video(self):
        rig = Rig(self.out, [Critique("revise", ["off screen"])], fail_revision_render=True)
        result = self.make(rig, background=True)
        self.assertTrue(result.ok)
        self.assertFalse(result.revised)
        self.assertEqual(rig.studio.video_path(result.key).read_text(), GOOD)
        self.assertEqual((self.out / f"{result.key}.py").read_text(), GOOD)
        self.assertIn("first version kept", result.critic_text)

    def test_revision_that_fails_the_code_check_is_not_rendered(self):
        rig = Rig(self.out, [Critique("revise", ["wrong math"])], revision_code="import os\n" + GOOD)
        result = self.make(rig, background=True)
        self.assertTrue(result.ok and not result.revised)
        self.assertEqual(len(rig.renders), 1)

    def test_critic_error_lets_the_clip_through(self):
        rig = Rig(self.out, [Critique("error", error="quota")])
        result = self.make(rig, background=True)
        self.assertTrue(result.ok and not result.revised)
        self.assertEqual(len(rig.renders), 1)
        self.assertIn("critic failed", result.critic_text)

    def test_live_requests_skip_the_critic_by_default(self):
        rig = Rig(self.out, [])
        result = self.make(rig)
        self.assertTrue(result.ok)
        self.assertEqual(rig.reviews, [])
        self.assertEqual(result.critic_text, "")

    def test_live_requests_reviewed_when_switched_on(self):
        rig = Rig(self.out, [Critique("pass")], critic_live=True)
        self.assertTrue(self.make(rig).ok)
        self.assertEqual(len(rig.reviews), 1)

    def test_cached_clip_is_not_reviewed_again(self):
        rig = Rig(self.out, [Critique("revise", ["overlap"])])
        first = self.make(rig, background=True)
        again = self.make(rig, background=True)
        self.assertTrue(again.cached)
        self.assertEqual(len(rig.reviews), 1)
        self.assertTrue(again.revised)
        self.assertEqual(again.critic["major"], ["overlap"])
        self.assertEqual(first.key, again.key)

    def test_library_clip_is_not_reviewed(self):
        rig = Rig(self.out, [])
        lib_key = "a" * 16
        (self.out / f"{lib_key}.mp4").write_bytes(b"library")

        async def lookup(*a, **kw):
            return lib_key

        rig.studio.lookup = lookup
        rig.studio.finder.hit_id = lambda *a, **kw: "calc-power-rule"
        result = self.make(rig, background=True)
        self.assertEqual(result.library_id, "calc-power-rule")
        self.assertEqual(rig.reviews, [])
        self.assertEqual(rig.renders, [])
        self.assertEqual(rig.studio.critic_text(lib_key), "")


class PrebuildCriticTest(unittest.TestCase):
    def test_debug_status_carries_the_verdict(self):
        async def run(out):
            rig = Rig(out, [Critique("revise", ["labels overlap"])])
            sent = []

            async def identify(page, current):
                return {"problem": "Solve 2x + 3 = 7", "concept": "two-step equations",
                        "plan": "balance", "avoid": "2x + 3 = 7", "same": False}

            async def status(msg):
                sent.append(msg)

            pre = AnimationPrebuilder(rig.studio, identify, status=status, min_gap=0)
            self.assertTrue(pre.see_page("Q1. Solve 2x + 3 = 7\nLast line: 2x = 4"))
            for _ in range(200):
                await asyncio.sleep(0.01)
                if sent and sent[-1]["state"] == "ready":
                    break
            ready = sent[-1]
            self.assertEqual(ready["state"], "ready")
            self.assertIn("1 major (labels overlap)", ready["critic"])
            self.assertIn("re-rendered once", ready["critic"])
            self.assertNotIn("critic", sent[0])  # drawing: no verdict yet
            pre.close()

        with tempfile.TemporaryDirectory() as tmp:
            asyncio.run(run(Path(tmp)))


if __name__ == "__main__":
    unittest.main()
