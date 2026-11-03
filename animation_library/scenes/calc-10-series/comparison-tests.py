import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "comparison-tests",
    "title": "Direct and limit comparison tests",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 10: Infinite sequences and series",
    "ced_topics": ["10.6"],
    "concept": "comparison tests: a positive series smaller than a convergent one converges, larger than a divergent one diverges; the limit comparison test compares aₙ/bₙ with a known series",
    "description": "Bars of 1/(n² + 1) sit under bars of 1/n², whose sum is finite, so the smaller series converges; then the limit of the ratio of the two terms is 1, a positive finite number, for the limit comparison test.",
    "tags": ["comparison test", "direct comparison test", "limit comparison test", "series", "converge", "diverge", "bigger than", "smaller than", "p-series"],
    "aliases": ["compare to a p-series", "limit comparison", "smaller than a convergent series"],
    "example": "Σ 1/(n² + 1) vs Σ 1/n²",
}


class ComparisonTests(BoardScene):
    def construct(self):
        self.title("Comparison tests")
        ax = Axes(x_range=[0, 8, 1], y_range=[0, 1.1, 0.5], x_length=6.4, y_length=3.8,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(LEFT * 3 + DOWN * 0.4)
        self.play(Create(ax))
        def bars(fn, col, op, shift=0):
            return VGroup(*[Rectangle(width=0.5, height=max(0.01, ax.c2p(0, fn(n))[1] - ax.c2p(0, 0)[1]),
                                      color=col, fill_opacity=op, stroke_width=1.5).move_to(ax.c2p(n + shift, fn(n) / 2)) for n in range(1, 8)])
        big = bars(lambda n: 1 / n ** 2, C2, 0.25)
        small = bars(lambda n: 1 / (n ** 2 + 1), C3, 0.7)
        self.play(FadeIn(big))
        panel = side_panel(T("Σ 1/n² converges (p = 2)", MID, C2), T("1/(n² + 1) < 1/n²", MID, C3),
                           T("smaller than convergent → converges", MID, HI), T("bigger than divergent → diverges", SMALL),
                           T("limit test: lim aₙ/bₙ = 1 (finite, > 0)", SMALL, C2), center_x=3.8)
        self.play(Write(panel[0]))
        self.caption("A known series to compare with.")
        self.play(FadeIn(small), Write(panel[1]))
        self.caption("Every bar of ours fits inside the known bar.")
        self.play(Write(panel[2]))
        self.play(Write(panel[3]))
        self.caption("The comparison must point the right way to decide.", wait=1.5)
        self.play(Write(panel[4]))
        self.caption("Limit comparison: if the ratio → positive number, same fate.", color=HI, wait=2.5)
        self.ending("Which simpler series looks like yours for big n?")
