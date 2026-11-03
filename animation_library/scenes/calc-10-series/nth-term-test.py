import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "nth-term-test",
    "title": "The nth term test for divergence",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 10: Infinite sequences and series",
    "ced_topics": ["10.3"],
    "concept": "the nth term test: if the terms do not go to 0 the series diverges; terms going to 0 is necessary but not enough (harmonic series)",
    "description": "Bars for terms n/(n + 1) level off at 1, so the stacked partial sums grow forever (diverges); bars for 1/n shrink to 0 but the sum still grows without bound, so the test is inconclusive there.",
    "tags": ["nth term test", "divergence test", "terms go to zero", "series", "diverges", "inconclusive", "harmonic series"],
    "aliases": ["test for divergence", "limit of the terms", "if the terms don't go to zero"],
    "example": "Σ n/(n + 1) and Σ 1/n",
}


class NthTermTest(BoardScene):
    def construct(self):
        self.title("nth term test")
        ax = Axes(x_range=[0, 12, 1], y_range=[0, 1.2, 0.5], x_length=6.4, y_length=3.2,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(LEFT * 3 + DOWN * 0.4)
        self.play(Create(ax))
        def bars(fn, col):
            return VGroup(*[Rectangle(width=0.36, height=max(0.01, ax.c2p(0, fn(n))[1] - ax.c2p(0, 0)[1]),
                                      color=col, fill_opacity=0.7, stroke_width=0).move_to(ax.c2p(n, fn(n) / 2)) for n in range(1, 12)])
        b1 = bars(lambda n: n / (n + 1), C3)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in b1], lag_ratio=0.1), run_time=2)
        panel = side_panel(T("aₙ = n/(n + 1) → 1", MID, C3), T("terms → 1, not 0: DIVERGES", MID, C3),
                           T("aₙ = 1/n → 0", MID, C2), T("terms → 0: test says nothing", MID, C2),
                           T("(Σ 1/n still diverges!)", SMALL), center_x=3.8)
        self.play(Write(panel[0]))
        self.caption("Adding pieces close to 1 forever: the sum can't settle.")
        self.play(Write(panel[1]))
        b2 = bars(lambda n: 1 / n, C2)
        self.play(ReplacementTransform(b1, b2), Write(panel[2]))
        self.caption("If the terms do go to 0, this test can't decide.")
        self.play(Write(panel[3]))
        self.play(Write(panel[4]))
        self.caption("Use it first, but only to show divergence.", color=HI, wait=2.5)
        self.ending("What do the terms of your series approach?")
