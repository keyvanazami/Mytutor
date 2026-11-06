"""Prebuilt AP animation library (animation_library.py) and its use by the
studio and the prebuilder before anything is written or rendered."""
import ast
import asyncio
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from python_backend.animation_library import (
    AnimationLibrary,
    LibraryEntry,
    LibraryMatcher,
    MatchContext,
    choose_prompt,
    parse_choice,
    parse_choice_full,
    same_idea,
    shows_avoided,
    words,
)
from python_backend.animation_prebuild import AnimationPrebuilder
from python_backend.animations import AnimationStudio, is_valid_key

REPO = Path(__file__).resolve().parents[2]
LIB = REPO / "animation_library"


def _script():
    spec = importlib.util.spec_from_file_location("animation_library_script", REPO / "scripts" / "animation_library.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class IndexTest(unittest.TestCase):
    """The committed index matches the scene files and is usable."""

    def setUp(self):
        self.index = json.loads((LIB / "index.json").read_text(encoding="utf-8"))
        self.entries = self.index["animations"]

    def test_index_is_up_to_date_with_the_scenes(self):
        built = _script().build_index()
        self.assertEqual(built, self.index, "run: python scripts/animation_library.py index")

    def test_every_entry_points_at_a_real_scene(self):
        ids = [e["id"] for e in self.entries]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 340)
        for e in self.entries:
            scene = LIB / e["scene_file"]
            self.assertTrue(scene.is_file(), e["id"])
            tree = ast.parse(scene.read_text(encoding="utf-8"))
            classes = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
            self.assertEqual(classes, [e["scene_class"]], e["id"])
            self.assertEqual(e["video"], f"videos/{e['id']}.mp4")
            self.assertTrue(e["tags"] and e["concept"] and e["description"], e["id"])
            self.assertTrue(set(e["courses"]) <= set(_script().COURSE_ORDER), e["id"])
            self.assertTrue(e["course_ids"], e["id"])

    def test_covers_every_course_unit(self):
        units = {e["unit"].split(":")[0] for e in self.entries}
        for n in range(1, 11):
            self.assertIn(f"Calc {n}", units)
        for n in range(1, 4):
            self.assertIn(f"Precalc {n}", units)
        for n in range(1, 10):
            self.assertIn(f"Stats {n}", units)
        # The other AP courses, by College Board CED unit number.
        expected = {"Mech": range(1, 9), "Phys": range(9, 16), "EM": range(8, 14), "Chem": range(1, 10),
                    "Bio": range(1, 9), "EnvSci": range(1, 10), "CSA": range(1, 5), "CSP": range(1, 6),
                    "Micro": range(1, 7), "Macro": range(2, 7), "Psych": range(1, 6), "HuGeo": range(1, 8),
                    "Gov": range(1, 6)}
        for prefix, numbers in expected.items():
            for n in numbers:
                self.assertIn(f"{prefix} {n}", units)

    def test_scenes_only_use_text_so_no_latex_is_needed(self):
        for e in self.entries:
            code = (LIB / e["scene_file"]).read_text(encoding="utf-8")
            for name in ("MathTex(", "Tex(", "include_numbers=True", "add_coordinates"):
                self.assertNotIn(name, code, e["id"])

    def test_keys_are_valid_video_keys(self):
        lib = AnimationLibrary.load(LIB)
        keys = {e.key for e in lib.entries}
        self.assertEqual(len(keys), len(lib.entries))
        self.assertTrue(all(is_valid_key(k) for k in keys))


class WordMatchTest(unittest.TestCase):
    def setUp(self):
        self.lib = AnimationLibrary.load(LIB)

    def top(self, query):
        return [e.id for _, e in self.lib.shortlist(query, rendered_only=False)][:3]

    def test_finds_the_right_animation_by_words(self):
        cases = {
            "the chain rule for a composite function": "chain-rule",
            "approximating area under a curve with left and right rectangles": "riemann-sums",
            "why the derivative of sin x is cos x": "derivatives-sin-cos",
            "volume of a solid of revolution with washers": "volume-disc-washer",
            "interval of convergence of a power series": "power-series-interval",
            "implicit differentiation of a circle": "implicit-differentiation",
            "separating variables in dy/dt = ky": "separation-of-variables",
            "l'hopital's rule for a 0/0 limit": "lhopitals-rule",
            "related rates ladder sliding down a wall": "related-rates",
            "is it an outlier using the 1.5 IQR rule": "boxplot-five-number-summary",
            "what does 95% confident mean": "confidence-interval-proportion",
            "probability of exactly 3 successes in 5 trials binomial": "binomial-distribution",
            "central limit theorem sample means": "central-limit-theorem",
            "chi-square test expected counts in a two-way table": "chi-square-independence",
            "conditional probability with a tree diagram": "conditional-probability-tree",
            "stratified vs cluster sample": "sampling-methods",
        }
        for query, want in cases.items():
            self.assertEqual(self.top(query)[0], want, query)

    def test_close_topics_are_both_shortlisted(self):
        self.assertIn("sinusoidal-transformations", self.top("amplitude and period of a sine graph")[:2])

    def test_word_match_alone_never_claims_an_unrelated_idea(self):
        with tempfile.TemporaryDirectory() as t:
            every = fake_library(Path(t), *[e.id for e in self.lib.entries])
            m = LibraryMatcher(every)  # no model: word match only
            for query in ("dividing fractions with pizza slices", "solving a two-step equation",
                          "products of things", "graphing a line from its slope"):
                self.assertIsNone(asyncio.run(m.find(query)), query)
            self.assertEqual(asyncio.run(m.find("the chain rule for composite functions")).id, "chain-rule")

    def test_words_are_normalised(self):
        self.assertEqual(words("Derivatives of the Functions"), words("derivative function"))
        self.assertIn("x2", words("x² + 1"))


class AvoidTest(unittest.TestCase):
    def test_skips_an_entry_showing_the_students_problem(self):
        e = LibraryEntry(id="u", title="u-sub", concept="u-substitution", example="∫ 2x cos(x²) dx")
        self.assertTrue(shows_avoided(e, "∫ 2x cos(x^2) dx, sin(x^2) + C"))
        self.assertFalse(shows_avoided(e, "∫ 3x² eˣ³ dx"))
        self.assertFalse(shows_avoided(e, ""))
        self.assertFalse(shows_avoided(e, "x, 2"))  # single symbols don't count


def fake_library(tmp: Path, *ids_with_video: str) -> AnimationLibrary:
    src = json.loads((LIB / "index.json").read_text(encoding="utf-8"))
    (tmp / "index.json").write_text(json.dumps(src), encoding="utf-8")
    (tmp / "videos").mkdir()
    for i in ids_with_video:
        (tmp / "videos" / f"{i}.mp4").write_bytes(b"mp4")
    return AnimationLibrary.load(tmp)


class MatcherTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lib = fake_library(Path(self.tmp.name), "chain-rule", "riemann-sums", "product-rule")

    def tearDown(self):
        self.tmp.cleanup()

    def test_model_picks_from_the_shortlist(self):
        seen = {}

        async def choose(request, cands):
            seen["ids"] = [c.id for c in cands]
            seen["prompt"] = choose_prompt(request, cands)
            return "chain-rule"

        m = LibraryMatcher(self.lib, choose)
        e = asyncio.run(m.find("differentiating a function inside another function", "gears turning at different rates"))
        self.assertEqual(e.id, "chain-rule")
        self.assertIn("chain-rule", seen["ids"])
        self.assertNotIn("limit-intuition", seen["ids"])  # not rendered here
        self.assertIn("same idea", seen["prompt"].lower())

    def test_model_can_say_none(self):
        async def choose(request, cands):
            return ""

        self.assertIsNone(asyncio.run(LibraryMatcher(self.lib, choose).find("the chain rule")))

    def test_word_match_when_the_model_fails(self):
        async def choose(request, cands):
            raise RuntimeError("quota")

        m = LibraryMatcher(self.lib, choose)
        self.assertEqual(asyncio.run(m.find("the chain rule for composite functions")).id, "chain-rule")
        self.assertIsNone(asyncio.run(m.find("products of things")))  # weak words alone aren't enough

    def test_nothing_rendered_nothing_found(self):
        with tempfile.TemporaryDirectory() as t:
            empty = fake_library(Path(t))
            self.assertIsNone(asyncio.run(LibraryMatcher(empty).find("the chain rule")))

    def test_parse_choice(self):
        cands = [self.lib.get("chain-rule")]
        self.assertEqual(parse_choice('{"id": "chain-rule"}', cands), "chain-rule")
        self.assertEqual(parse_choice('{"id": "none"}', cands), "")
        self.assertIsNone(parse_choice('{"id": "made-up"}', cands))
        self.assertIsNone(parse_choice("nope", cands))

    def test_related_is_not_enough(self):
        async def choose(request, cands):
            return {"id": "chain-rule", "fit": "partial", "why": "a different rule", "core_idea": "power rule"}

        m = LibraryMatcher(self.lib, choose)
        self.assertIsNone(asyncio.run(m.find("the chain rule")))
        self.assertIn("partial", m.last.summary())
        self.assertIn("power rule", m.last.why)

    def test_context_goes_to_the_model(self):
        seen = {}

        async def choose(request, cands):
            seen["request"] = request
            return {"id": "chain-rule", "fit": "exact", "why": "composite", "core_idea": "chain rule"}

        ctx = MatchContext("calc", "AP Calculus AB / BC", "Calc 3: Composite functions", "Find d/dx sin(5x)")
        e = asyncio.run(LibraryMatcher(self.lib, choose).find("the chain rule", "gears", context=ctx))
        self.assertEqual(e.id, "chain-rule")
        self.assertIn("The student's problem: Find d/dx sin(5x)", seen["request"])
        self.assertIn("Calc 3", seen["request"])

    def test_parse_choice_full(self):
        cands = [self.lib.get("chain-rule")]
        full = parse_choice_full('{"core_idea": "x", "id": "chain-rule", "fit": "partial", "why": "near"}', cands)
        self.assertEqual((full["id"], full["fit"]), ("chain-rule", "partial"))
        self.assertEqual(parse_choice('{"id": "chain-rule", "fit": "partial"}', cands), "")
        self.assertEqual(parse_choice('{"id": "chain-rule", "fit": "exact"}', cands), "chain-rule")


class CourseAndIdeaTest(unittest.TestCase):
    def test_other_courses_left_out_when_the_course_has_matches(self):
        lib = AnimationLibrary.load(LIB)
        ctx = MatchContext(course_id="biology")
        ids = [e for _, e in lib.shortlist("rate of change", 10, rendered_only=False, context=ctx)]
        self.assertTrue(ids)
        self.assertTrue(all("biology" in e.course_ids or not e.course_ids for e in ids))

    def test_same_idea(self):
        self.assertFalse(same_idea("The Power Rule in differentiation",
                                   "using the additive identity property to find a missing value"))
        self.assertTrue(same_idea("the power rule", "power rule for derivatives"))
        self.assertFalse(same_idea("chain rule", "power rule"))
        self.assertTrue(same_idea("two-step equations", "solving two-step equations"))
        self.assertTrue(same_idea("", "anything"))


class StudioUsesLibraryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "lib").mkdir()
        self.lib = fake_library(root / "lib", "chain-rule")
        self.out = root / "out"
        self.writes, self.renders, self.asks = [], [], []

    def tearDown(self):
        self.tmp.cleanup()

    def studio(self, *, render=True, choice="chain-rule"):
        async def generate(prompt):
            self.writes.append(prompt)
            return "```python\nfrom manim import *\nclass MathScene(Scene):\n    def construct(self):\n        pass\n```"

        async def do_render(code, out):
            self.renders.append(code)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(b"mp4")

        async def choose(request, cands):
            self.asks.append(request)
            return choice

        return AnimationStudio(generate, do_render if render else None, out_dir=self.out,
                               library=LibraryMatcher(self.lib, choose))

    def test_library_video_plays_without_writing_or_rendering(self):
        async def run():
            s = self.studio()
            r = await s.make("the chain rule", "gears", "d/dx sin(5x)")
            self.assertTrue(r.ok and r.cached)
            self.assertEqual(r.library_id, "chain-rule")
            self.assertEqual(r.key, self.lib.get("chain-rule").key)
            self.assertTrue(is_valid_key(r.key))
            self.assertEqual(s.video_path(r.key), self.lib.video_path(self.lib.get("chain-rule")))
            self.assertTrue(s.has_video(r.key))
            await s.make("the chain rule", "gears", "d/dx sin(5x)")
            self.assertEqual((self.writes, self.renders, len(self.asks)), ([], [], 1))  # lookup remembered

        asyncio.run(run())

    def test_falls_back_to_drawing_when_nothing_matches(self):
        async def run():
            s = self.studio(choice="")
            r = await s.make("the chain rule", "a different picture")
            self.assertTrue(r.ok)
            self.assertEqual(r.library_id, "")
            self.assertEqual(len(self.renders), 1)

        asyncio.run(run())

    def test_library_only_studio_fails_cleanly(self):
        async def run():
            s = self.studio(render=False, choice="")
            self.assertFalse(s.can_render)
            r = await s.make("dividing fractions")
            self.assertFalse(r.ok)
            self.assertIn("manim is not installed", r.error)
            self.assertEqual(self.writes, [])  # no Gemini call for a scene it can't render
            hit = await self.studio(render=False).make("the chain rule")
            self.assertTrue(hit.ok)

        asyncio.run(run())

    def test_prebuilder_uses_the_library_without_counting_a_render(self):
        async def run():
            notes, ready = [], []

            async def identify(page, current):
                return {"problem": "Find d/dx sin(5x)", "same": False, "concept": "the chain rule",
                        "plan": "gears", "avoid": "sin(5x), 5cos(5x)"}

            async def status(msg):
                notes.append(msg)

            async def on_ready(p):
                ready.append(p)

            s = self.studio()
            pre = AnimationPrebuilder(s, identify, status=status, on_ready=on_ready, min_gap=0)
            self.assertTrue(pre.see_page("Find d/dx sin(5x)\nLast line: cos(5x)"))
            await pre._check_task
            self.assertEqual(pre.problem.state, "ready")
            self.assertEqual(pre.problem.key, self.lib.get("chain-rule").key)
            self.assertEqual(pre.renders, 0)
            self.assertEqual(len(ready), 1)
            self.assertEqual(self.renders, [])
            self.assertEqual(notes[-1]["state"], "ready")
            res = await pre.result(pre.prepared())
            self.assertTrue(res.ok and res.cached)

        asyncio.run(run())


class ServerToolStatusTest(unittest.TestCase):
    def test_library_videos_turn_the_tool_on_without_manim(self):
        from python_backend import animations

        with mock.patch.object(animations, "manim_command", return_value=None), \
                mock.patch.object(animations, "rendered_count", return_value=3):
            self.assertIsNone(animations.animations_off_reason(object()))
        with mock.patch.object(animations, "manim_command", return_value=None), \
                mock.patch.object(animations, "rendered_count", return_value=0):
            self.assertIn("manim not installed", animations.animations_off_reason(object()))


class OfferWhenStrugglingTest(unittest.TestCase):
    def test_prompt_lists_ready_animations_and_when_to_offer(self):
        from python_backend import tutor_mode

        with mock.patch.object(tutor_mode, "_ready_topics", return_value=["The unit circle", "Riemann sums"]):
            text = tutor_mode.build_tutor_system_instruction(animations=True)
        self.assertIn("The unit circle; Riemann sums", text)
        self.assertIn("a hint on it", text)
        self.assertIn("Want to see it?", text)
        with mock.patch.object(tutor_mode, "_ready_topics", return_value=["The unit circle"]):
            self.assertNotIn("Ready-made animations", tutor_mode.build_tutor_system_instruction(animations=False))
        with mock.patch.object(tutor_mode, "_ready_topics", return_value=[]):
            self.assertNotIn("Ready-made animations", tutor_mode.build_tutor_system_instruction(animations=True))

    def test_ready_topics_are_the_rendered_entries(self):
        from python_backend import animation_library as al

        lib = al.AnimationLibrary.load()
        with mock.patch.object(al.AnimationLibrary, "has_video", lambda self, e: e.id == "unit-circle"):
            self.assertEqual(al.ready_topics(), [lib.get("unit-circle").title])
        with mock.patch.object(al.AnimationLibrary, "has_video", lambda self, e: False):
            self.assertEqual(al.ready_topics(), [])


if __name__ == "__main__":
    unittest.main()


class CurriculumGroundingTest(unittest.TestCase):
    """Scenes of the non-math courses cite real College Board CED units and
    topic codes (curriculum/<course id>.json). Skipped until curriculum/
    is in the checkout; the math courses are checked by test_curriculum.py."""

    MATH = {"precalc", "calc", "stats"}

    def test_scene_units_and_topics_exist_in_the_ced(self):
        cur = REPO / "curriculum"
        if not cur.is_dir():
            self.skipTest("curriculum/ not present")
        entries = json.loads((LIB / "index.json").read_text(encoding="utf-8"))["animations"]
        checked = 0
        for e in entries:
            number = int(e["unit"].split(":")[0].split()[-1])
            title = e["unit"].split(":", 1)[1].strip()
            for cid in e["course_ids"]:
                if cid in self.MATH:
                    continue
                path = cur / f"{cid}.json"
                self.assertTrue(path.is_file(), (e["id"], cid))
                course = json.loads(path.read_text(encoding="utf-8"))
                unit = next((u for u in course["units"] if u["number"] == number), None)
                self.assertIsNotNone(unit, (e["id"], cid, number))
                self.assertEqual(title.lower(), unit["title"].lower(), (e["id"], cid))
                codes = {t["code"] for t in unit["topics"]}
                for code in e.get("ced_topics") or []:
                    self.assertIn(code, codes, (e["id"], cid))
                checked += 1
        self.assertGreater(checked, 0)
