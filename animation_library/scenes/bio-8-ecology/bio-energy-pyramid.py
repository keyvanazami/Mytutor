import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-energy-pyramid",
    "title": "Energy pyramid: the 10% rule",
    "courses": ["AP Biology"],
    "unit": "Bio 8: Ecology",
    "ced_topics": ["8.2"],
    "concept": "Energy flows one way through trophic levels; only about 10% of the energy at one level is stored in the biomass of the next, because most is used for cellular respiration and lost as heat, so each level holds far less energy and food chains are short",
    "description": "An energy pyramid builds from the bottom: producers with 10,000 kcal, then primary consumers 1,000 kcal, secondary consumers 100 kcal and tertiary consumers 10 kcal. For each step a stream of ten dots leaves the lower bar: one rises into the next level and nine curl away as heat (respiration). The level names sit on the right and 10,000 → 1,000 → 100 → 10 is summarised at the end.",
    "tags": ["energy pyramid", "10 percent rule", "trophic levels", "energy flow in ecosystems", "producers and consumers", "heat loss respiration", "trophic efficiency", "food chain length", "primary consumer", "kilocalories"],
    "aliases": ["how much energy passes to the next trophic level", "why are food chains short", "how to use the 10 percent rule"],
    "example": "10,000 kcal producers → 1,000 → 100 → 10 kcal",
}


class BioEnergyPyramid(BoardScene):
    def construct(self):
        self.title("Energy pyramid: the 10% rule")
        cx = -2.0
        ys = [-1.85, -0.8, 0.25, 1.3]
        ws = [7.0, 5.2, 3.4, 1.9]
        cols = [C2, C1, C3, C4]
        kcal = ["10,000 kcal", "1,000 kcal", "100 kcal", "10 kcal"]
        names = ["producers", "primary consumers", "secondary consumers", "tertiary consumers"]
        bars = VGroup(*[Rectangle(width=w, height=0.95, color=c, stroke_width=3).set_fill(c, 0.4).move_to([cx, y, 0])
                        for w, y, c in zip(ws, ys, cols)])
        kt = VGroup(*[T(k, SMALL if i < 3 else 24).move_to(b) for i, (k, b) in enumerate(zip(kcal, bars))])
        nt = VGroup(*[T(n, SMALL, c).move_to([cx + 4.0, y, 0], aligned_edge=LEFT).align_to([2.1, 0, 0], LEFT)
                      for n, y, c in zip(names, ys, cols)])
        self.play(GrowFromEdge(bars[0], DOWN), Write(kt[0]), Write(nt[0]))
        self.caption("Producers store 10,000 kcal from sunlight.", wait=0.6)
        heat = T("heat (respiration)", SMALL, C3).move_to([-5.0, 2.45, 0])
        for i in range(3):
            self.play(GrowFromEdge(bars[i + 1], DOWN), run_time=0.6)
            top = bars[i].get_top()
            dots = VGroup(*[Dot(top + RIGHT * (k - 4.5) * 0.25 + DOWN * 0.25, radius=0.07, color=HI) for k in range(10)])
            self.play(FadeIn(dots), run_time=0.3)
            anims = [dots[4].animate.move_to(bars[i + 1].get_center() + DOWN * 0.2)]
            for k in range(10):
                if k == 4:
                    continue
                end = bars[i].get_left() + LEFT * (0.5 + 0.08 * k) + UP * (0.6 + 0.07 * k)
                anims.append(dots[k].animate.move_to(end).set_color(C3).set_opacity(0.7))
            if i == 0:
                anims.append(Write(heat))
            self.play(*anims, run_time=1.0)
            self.play(FadeOut(dots), Write(kt[i + 1]), Write(nt[i + 1]), run_time=0.6)
            if i == 0:
                self.caption("Only about 10% reaches the next level.", wait=0.6)
                self.caption("About 90% is used and lost as heat.", wait=0.6)
        self.caption("10,000 → 1,000 → 100 → 10 kcal.", color=HI, wait=0.8)
        self.caption("So food chains rarely have more than 4-5 levels.", wait=1.2)
        self.ending("How many levels up is the organism in your problem?")
