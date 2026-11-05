"""Saved generated animations with metadata (animation_store.py)."""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from python_backend import animations
from python_backend.animation_prebuild import AnimationPrebuilder, fingerprint
from python_backend.animation_store import AnimationStore, SavedAnimation, scene_texts
from python_backend.animations import AnimationStudio

SCENE = '''from manim import *

class MathScene(Scene):
    def construct(self):
        self.play(Write(Text("Complete the square: x² + 6x + 9", font_size=40)))
'''


class Fakes:
    def __init__(self):
        self.written = 0
        self.renders = []
        self.choices = []

    async def generate(self, prompt):
        self.written += 1
        return SCENE

    async def render(self, code, path):
        self.renders.append(path.stem)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"mp4 bytes")

    def chooser(self, pick):
        async def choose(request, candidates):
            self.choices.append((request, [c.id for c in candidates]))
            return pick(candidates)

        return choose


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
        self.fakes = Fakes()

    def tearDown(self):
        self.tmp.cleanup()

    def studio(self, **kw):
        kw.setdefault("model", "test-model")
        return AnimationStudio(self.fakes.generate, self.fakes.render, out_dir=self.out, **kw)

    def run_(self, coro):
        return asyncio.run(coro)

    def test_render_saves_code_and_metadata(self):
        studio = self.studio()
        meta = {"source": "live", "session_id": "20261105T200000Z-abc123", "unit": "Precalc 1", "course": ""}
        result = self.run_(studio.make("completing the square", "turn x² + 6x into a square", "x² + 4x = 5", meta=meta))
        self.assertTrue(result.ok)
        self.assertTrue((self.out / f"{result.key}.py").read_text().startswith("from manim"))
        data = json.loads((self.out / f"{result.key}.json").read_text())
        self.assertEqual(data["key"], result.key)
        self.assertEqual(data["concept"], "completing the square")
        self.assertEqual(data["plan"], "turn x² + 6x into a square")
        self.assertEqual(data["avoid"], "x² + 4x = 5")
        self.assertEqual(data["source"], "live")
        self.assertEqual(data["session_id"], "20261105T200000Z-abc123")
        self.assertEqual(data["unit"], "Precalc 1")
        self.assertEqual(data["course"], "")  # empty values don't overwrite defaults
        self.assertEqual(data["model"], "test-model")
        self.assertEqual(data["generator_version"], animations.GENERATOR_VERSION)
        self.assertEqual(data["attempts"], 1)
        self.assertGreaterEqual(data["render_seconds"], 0)
        self.assertEqual(data["video_bytes"], len(b"mp4 bytes"))
        self.assertTrue(data["created_at"].endswith("Z"))
        self.assertEqual(data["uses"], 0)

    def test_same_request_after_restart_plays_saved_and_counts_use(self):
        first = self.run_(self.studio().make("completing the square"))
        again = self.run_(self.studio().make("completing the square"))  # a new server
        self.assertTrue(again.ok and again.cached and again.saved)
        self.assertEqual(again.key, first.key)
        self.assertEqual(self.fakes.written, 1)
        clip = AnimationStore(self.out).get(first.key)
        self.assertEqual(clip.uses, 1)
        self.assertTrue(clip.last_used_at)

    def test_other_wording_reuses_saved_clip_via_model_pick(self):
        made = self.run_(self.studio().make("completing the square", "make x² + 6x a perfect square"))
        studio = self.studio(saved_choose=self.fakes.chooser(lambda cands: cands[0].id))
        result = self.run_(studio.make("completing the square to solve a quadratic", "an area model"))
        self.assertTrue(result.ok and result.saved)
        self.assertEqual(result.key, made.key)
        self.assertEqual(result.url, f"/api/animations/{made.key}.mp4")
        self.assertEqual(self.fakes.written, 1)  # nothing new drawn
        self.assertEqual(self.fakes.choices[0][1], [f"saved-{made.key}"])
        self.assertEqual(studio.video_path(result.key), self.out / f"{made.key}.mp4")

    def test_model_can_say_none(self):
        self.run_(self.studio().make("completing the square"))
        studio = self.studio(saved_choose=self.fakes.chooser(lambda cands: ""))
        result = self.run_(studio.make("completing the square in a circle equation"))
        self.assertFalse(result.saved)
        self.assertEqual(self.fakes.written, 2)

    def test_saved_clip_showing_the_students_numbers_is_skipped(self):
        self.run_(self.studio().make("completing the square"))
        studio = self.studio(saved_choose=self.fakes.chooser(lambda cands: cands[0].id))
        # The saved scene writes "x² + 6x + 9" on the board.
        result = self.run_(studio.make("completing the square", "area model", avoid="x² + 6x + 9, x = -3"))
        self.assertFalse(result.saved)
        self.assertEqual(self.fakes.choices, [])  # never offered to the model
        self.assertEqual(self.fakes.written, 2)

    def test_reuse_switch(self):
        self.run_(self.studio().make("completing the square"))
        with mock.patch.object(animations, "REUSE_ENABLED", False):
            studio = self.studio(saved_choose=self.fakes.chooser(lambda cands: cands[0].id))
            result = self.run_(studio.make("completing the square", "area model"))
        self.assertFalse(result.saved)
        self.assertEqual(self.fakes.written, 2)
        self.assertTrue((self.out / f"{result.key}.json").is_file())  # still saved

    def test_broken_or_orphan_metadata_is_ignored(self):
        (self.out / "aaaaaaaaaaaaaaaa.json").write_text("{not json")
        (self.out / "bbbbbbbbbbbbbbbb.json").write_text(json.dumps({"key": "bbbbbbbbbbbbbbbb", "concept": "x"}))
        (self.out / "cccccccccccccccc.mp4").write_bytes(b"old clip, no metadata")
        self.assertEqual(AnimationStore(self.out).all(), [])
        self.assertTrue(self.run_(self.studio().make("halves")).ok)

    def test_prebuild_problem_is_remembered_across_restarts(self):
        async def identify(page, current):
            return {"problem": "Solve x² + 4x = 5", "concept": "completing the square",
                    "plan": "an area model", "avoid": "x² + 4x = 5", "same": False}

        async def run(studio):
            pre = AnimationPrebuilder(studio, identify, min_gap=0, meta=lambda: {"session_id": "s1", "course": "AP Precalculus"})
            pre.see_page("Q3. Solve x² + 4x = 5\nLast line: x² + 4x")
            for _ in range(100):
                await asyncio.sleep(0.01)
                if pre.problem is not None and pre.problem.state == "ready":
                    break
            return pre.problem

        first = self.run_(run(self.studio()))
        self.assertEqual(first.state, "ready")
        fp = fingerprint("Solve x² + 4x = 5")
        clip = AnimationStore(self.out).get(first.key)
        self.assertEqual(clip.source, "prebuild")
        self.assertEqual(clip.problem, "Solve x² + 4x = 5")
        self.assertEqual(clip.problem_fingerprint, fp)
        self.assertEqual(clip.session_id, "s1")
        self.assertEqual(clip.course, "AP Precalculus")

        restarted = self.studio()
        self.assertEqual(restarted.prepared, {fp: first.key})
        second = self.run_(run(restarted))
        self.assertEqual(second.state, "ready")
        self.assertEqual(self.fakes.written, 1)

    def test_live_clip_later_used_for_a_problem_gets_it_recorded(self):
        made = self.run_(self.studio().make("completing the square"))
        store = AnimationStore(self.out)
        studio = self.studio(store=store)
        studio.remember_prepared("f" * 16, made.key, "Solve x² + 2x = 3")
        clip = AnimationStore(self.out).get(made.key)
        self.assertEqual(clip.problem_fingerprint, "f" * 16)
        self.assertEqual(clip.problem, "Solve x² + 2x = 3")

    def test_scene_texts_and_unknown_fields(self):
        self.assertIn("Complete the square", scene_texts(SCENE))
        self.assertEqual(scene_texts("def ("), "")
        clip = SavedAnimation.from_dict({"key": "k", "concept": "c", "something_new": 1})
        self.assertEqual(clip.concept, "c")


if __name__ == "__main__":
    unittest.main()
