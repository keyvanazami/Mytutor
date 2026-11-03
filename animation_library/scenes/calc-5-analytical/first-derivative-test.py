import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "first-derivative-test",
    "title": "Increasing, decreasing and the first derivative test",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 5: Analytical applications of differentiation",
    "ced_topics": ["5.3", "5.4", "5.5"],
    "concept": "where f′ > 0 the function increases, where f′ < 0 it decreases; at a critical point a sign change of f′ from + to − is a local max, − to + a local min",
    "description": "A sign chart of f′ for f(x) = x³ − 3x is built under its graph: + on (−∞, −1), − on (−1, 1), + on (1, ∞), marking the local max at −1 and local min at 1.",
    "tags": ["first derivative test", "increasing", "decreasing", "critical points", "local maximum", "local minimum", "relative extrema", "sign chart", "f prime"],
    "aliases": ["where is f increasing", "relative max and min", "sign chart for f'"],
    "example": "f(x) = x³ − 3x",
}


class FirstDerivativeTest(BoardScene):
    def construct(self):
        self.title("Sign of f′ tells up or down")
        ax = Axes(x_range=[-2.3, 2.3, 1], y_range=[-2.5, 2.5, 1], x_length=8, y_length=3.6,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(UP * 0.7)
        f = lambda x: x ** 3 - 3 * x
        g = ax.plot(f, x_range=[-2.1, 2.1], color=C1, stroke_width=4)
        self.play(Create(ax), Create(g), run_time=1.5)
        self.caption("Critical points: where f′(x) = 3x² − 3 = 0, so x = ±1.")
        chart = NumberLine(x_range=[-2.3, 2.3, 1], length=8, color=GREY_B, include_tip=False, include_numbers=False).shift(DOWN * 1.9)
        ticks = VGroup(*[T(str(k), SMALL, GREY_A).next_to(chart.n2p(k), DOWN, buff=0.1) for k in (-1, 1)])
        lab = T("f′:", MID).next_to(chart, LEFT)
        self.play(Create(chart), FadeIn(ticks), FadeIn(lab))
        signs = [(-1.7, "+", C2, "rising"), (0, "−", C3, "falling"), (1.7, "+", C2, "rising")]
        for x0, sgn, col, word in signs:
            s = T(sgn, BIG, col).next_to(chart.n2p(x0), UP, buff=0.1)
            seg = ax.plot(f, x_range=[max(-2.1, x0 - 1 if x0 else -1), min(2.1, x0 + 1 if x0 else 1)] if x0 == 0 else ([-2.1, -1] if x0 < 0 else [1, 2.1]), color=col, stroke_width=7)
            w = T(word, SMALL, col).next_to(s, RIGHT, buff=0.15)
            self.play(Write(s), Create(seg), FadeIn(w), run_time=1)
            self.wait(0.6)
        mx = T("local max", SMALL, HI).next_to(ax.c2p(-1, 2), UP, buff=0.15)
        mn = T("local min", SMALL, HI).next_to(ax.c2p(1, -2), DOWN, buff=0.15)
        self.play(FadeIn(Dot(ax.c2p(-1, 2), color=HI)), Write(mx))
        self.caption("+ then −: local max.", wait=1.2)
        self.play(FadeIn(Dot(ax.c2p(1, -2), color=HI)), Write(mn))
        self.caption("− then +: local min. No sign change, no extremum.", color=HI, wait=2.5)
        self.ending("What signs does f′ have around your critical points?")
