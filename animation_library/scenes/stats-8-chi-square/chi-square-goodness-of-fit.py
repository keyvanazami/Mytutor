import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chi-square-goodness-of-fit",
    "title": "Chi-square goodness-of-fit test",
    "courses": ["AP Statistics"],
    "unit": "Stats 8: Inference for categorical data: chi-square",
    "ced_topics": ["8.2", "8.3"],
    "concept": "A goodness-of-fit test compares observed counts with the counts expected under H0; χ² = Σ (O − E)²/E, with df = categories − 1, and a big χ² in the right tail is evidence against the claimed distribution",
    "description": "Is a die fair? 60 rolls give 5, 8, 9, 8, 10, 20 against 10 expected for each face: observed and expected bars are drawn, each (O − E)²/E term is added to χ² = 13.4, and with df = 5 the right tail of the chi-square curve gives p ≈ 0.02.",
    "tags": ["chi-square", "goodness of fit", "chi-square test", "observed vs expected", "(O − E)²/E", "degrees of freedom", "chi-square distribution", "categorical data"],
    "aliases": ["is the die fair", "chi square formula", "chi-square GOF"],
    "example": "60 die rolls: 5, 8, 9, 8, 10, 20",
}


class ChiSquareGoodnessOfFit(BoardScene):
    def construct(self):
        self.title("Chi-square goodness of fit")
        obs = [5, 8, 9, 8, 10, 20]
        ax, nums = board_axes((0, 7, 1), (0, 20, 5), x_len=6.0, y_len=3.8, x_label="face", y_label="count", size=18)
        VGroup(ax, nums).move_to([-3.4, -0.4, 0])
        bars = VGroup(*[hist_bars(ax, [k + 1 - 0.35], [o], 0.7, color=C1)[0] for k, o in enumerate(obs)])
        exp = DashedLine(ax.c2p(0.4, 10), ax.c2p(6.6, 10), color=HI, stroke_width=3)
        el = T("expected 10", SMALL, HI).next_to(exp, UP, buff=0.05).shift(LEFT * 1.5)
        self.play(Create(ax), FadeIn(nums), run_time=0.8)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.12), run_time=1.3)
        self.play(Create(exp), Write(el))
        self.caption("H0: the die is fair, so each face expects 60/6 = 10.", wait=1.4)
        terms = [(o - 10) ** 2 / 10 for o in obs]
        lines = [T(f"({o} − 10)²/10 = {t:g}", SMALL, C3 if t > 3 else CHALK) for o, t in zip(obs, terms)]
        panel = side_panel(*lines, center_x=3.9, width=4.6, top=2.6, buff=0.15)
        for i, l in enumerate(panel):
            self.play(Write(l), Indicate(bars[i], color=C2), run_time=0.5)
        tot = T("χ² = 13.4", BIG, HI).next_to(panel, DOWN, buff=0.25, aligned_edge=LEFT)
        self.play(Write(tot))
        self.caption("Add up (observed − expected)² / expected.", wait=1.3)
        self.play(FadeOut(VGroup(ax, nums, bars, exp, el)), FadeOut(panel), tot.animate.move_to([3.6, 2.3, 0]))

        cax = Axes(x_range=[0, 20, 5], y_range=[0, 0.16, 0.05], x_length=9, y_length=3.2,
                   axis_config={"color": GREY_B, "include_tip": False, "include_numbers": False},
                   y_axis_config={"stroke_opacity": 0, "include_ticks": False}).move_to([-1.0, -1.0, 0])
        cn = VGroup(*[T(str(v), 20, GREY_A).next_to(cax.c2p(v, 0), DOWN, buff=0.12) for v in (0, 5, 10, 15, 20)])
        curve = cax.plot(lambda x: chi2_pdf(x, 5), x_range=[0.05, 20], color=C1, stroke_width=4)
        dl = T("df = 6 − 1 = 5", SMALL, C1).move_to(cax.c2p(14, 0.13))
        self.play(Create(cax), FadeIn(cn), Create(curve), Write(dl), run_time=1.3)
        tail = cax.get_area(curve, x_range=[13.4, 20], color=C3, opacity=0.9)
        pin = Line(cax.c2p(13.4, 0), cax.c2p(13.4, 0.05), color=C3, stroke_width=4)
        pv = T("p-value ≈ 0.02", MID, C3).next_to(tot, DOWN, buff=0.25)
        self.play(Create(pin), FadeIn(tail), Write(pv))
        self.caption("Far into the right tail: evidence the die is not fair.", color=HI, wait=2)
        self.ending("Check: all expected counts at least 5.")
