import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-ten-percent-rule",
    "title": "Energy pyramids and the 10% rule",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 1: The Living World: Ecosystems",
    "ced_topics": ["1.9", "1.10"],
    "concept": "Only about 10% of the energy at one trophic level is passed to the next; the other 90% is used for life processes and lost as heat, so energy pyramids narrow quickly and food chains stay short",
    "description": "An energy pyramid is built from 10,000 kcal of producers: each level up keeps 10% (1,000, 100, then 10 kcal) while red heat arrows leave the side of every level for the 90% lost to respiration; the scene ends by showing that only 0.1% of the producer energy reaches tertiary consumers.",
    "tags": ["10% rule", "ten percent rule", "energy pyramid", "trophic levels", "energy flow", "producers and consumers", "energy lost as heat", "trophic efficiency", "food chain length", "primary productivity"],
    "aliases": ["why is only 10% of energy passed on", "how much energy reaches the top predator", "why are food chains short"],
    "example": "producers 10,000 kcal → 1,000 → 100 → 10 kcal",
}


class EnvsciTenPercentRule(BoardScene):
    def construct(self):
        self.title("Energy pyramid: the 10% rule")
        widths = [6.4, 4.8, 3.2, 2.2]
        names = ["Producers", "Primary consumers", "Secondary consumers", "Tertiary consumers"]
        vals = ["10,000 kcal", "1,000 kcal", "100 kcal", "10 kcal"]
        cols = [C2, C1, C3, C4]
        cx, h, y0 = -2.4, 1.0, -2.2
        bars, labs, nms = VGroup(), VGroup(), VGroup()
        for i in range(4):
            r = Rectangle(width=widths[i], height=h, stroke_color=cols[i], stroke_width=3,
                          fill_color=cols[i], fill_opacity=0.35).move_to([cx, y0 + h / 2 + i * (h + 0.12), 0])
            bars.add(r)
            labs.add(T(vals[i], SMALL).move_to(r))
            nms.add(T(names[i], 24, cols[i]).move_to([1.6, r.get_y(), 0], aligned_edge=LEFT))
        self.play(GrowFromEdge(bars[0], DOWN), FadeIn(labs[0]), FadeIn(nms[0]), run_time=1)
        self.caption("Producers capture 10,000 kcal of sunlight energy.", wait=1)

        heat = VGroup()
        for i in range(1, 4):
            self.play(GrowFromEdge(bars[i], DOWN), FadeIn(nms[i]), run_time=0.6)
            up = Arrow(bars[i - 1].get_right() + UP * 0.1 + LEFT * 0.3, bars[i].get_right() + RIGHT * 0.05 + DOWN * 0.1,
                       buff=0, color=HI, stroke_width=4, max_tip_length_to_length_ratio=0.35)
            tag = T("× 0.1", 22, HI).next_to(up, RIGHT, buff=0.05)
            hl = bars[i - 1].get_left()
            w = Arrow(hl + RIGHT * 0.2, hl + LEFT * 1.0, buff=0, color=RED_C, stroke_width=5,
                      max_tip_length_to_length_ratio=0.3)
            self.play(GrowArrow(up), FadeIn(tag), GrowArrow(w), FadeIn(labs[i], shift=UP * 0.2), run_time=0.9)
            heat.add(w, up, tag)
            if i == 1:
                self.caption("Only about 10% moves up to the next level.", color=HI, wait=0.8)
                ht = T("heat", 24, RED_C).next_to(w, UP, buff=0.08)
                self.play(FadeIn(ht))
                heat.add(ht)
                self.caption("90% is used to live and lost as heat.", color=RED_C, wait=0.8)
        top_w = Arrow(bars[3].get_left() + RIGHT * 0.2, bars[3].get_left() + LEFT * 1.0, buff=0, color=RED_C,
                      stroke_width=5, max_tip_length_to_length_ratio=0.3)
        self.play(GrowArrow(top_w), run_time=0.6)
        self.caption("Each step up: multiply by 0.1.", wait=1.2)
        self.play(Indicate(labs[3], color=HI, scale_factor=1.4), run_time=1)
        self.caption("10 ÷ 10,000 = 0.1% reaches the top predator.", color=HI, wait=1.8)
        self.caption("So pyramids narrow fast and food chains stay short.", wait=1.6)
        self.ending("Which level do you start from in your problem?")
