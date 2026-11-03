import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "polynomial-zeros-multiplicity",
    "title": "Zeros and multiplicity",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 1: Polynomial and rational functions",
    "ced_topics": ["P 1.5", "P 1.7"],
    "concept": "zeros of a polynomial come from its factors; an odd multiplicity zero crosses the x-axis, an even multiplicity zero touches and bounces",
    "description": "f(x) = (x + 2)(x − 1)² is built from its factors: the graph crosses at x = −2 (multiplicity 1) and touches and turns at x = 1 (multiplicity 2) because a squared factor never changes sign.",
    "tags": ["zeros", "roots", "x-intercepts", "multiplicity", "factors", "bounce", "cross", "factored form", "polynomial graph"],
    "aliases": ["does the graph cross or touch", "repeated root", "graph from factored form"],
    "example": "(x + 2)(x − 1)²",
}


class PolynomialZerosMultiplicity(BoardScene):
    def construct(self):
        self.title("Zeros and multiplicity")
        ax, nums = board_axes((-3, 3, 1), (-4, 6, 2), x_len=6.6, y_len=4.8, size=18)
        VGroup(ax, nums).shift(LEFT * 3 + DOWN * 0.3)
        f = lambda x: (x + 2) * (x - 1) ** 2
        g = ax.plot(f, x_range=[-2.25, 2.1], color=C1, stroke_width=4)
        eq = side_panel(T("f(x) = (x + 2)(x − 1)²", MID, HI),
                        T("x = −2: power 1 → crosses", MID, C3),
                        T("x = 1: power 2 → touches", MID, C2),
                        T("(x − 1)² is never negative,", SMALL), T("so the sign doesn't flip at 1", SMALL), center_x=3.6)
        self.play(Create(ax), FadeIn(nums), Write(eq[0]), run_time=1.5)
        self.caption("Each factor gives a zero: x = −2 and x = 1.")
        z1, z2 = Dot(ax.c2p(-2, 0), color=C3, radius=0.1), Dot(ax.c2p(1, 0), color=C2, radius=0.1)
        self.play(FadeIn(z1), FadeIn(z2))
        self.play(Create(g), run_time=2.5)
        self.play(Indicate(z1, color=C3), Write(eq[1]))
        self.caption("Odd multiplicity: the graph passes through.")
        self.play(Indicate(z2, color=C2), Write(eq[2]))
        self.caption("Even multiplicity: it touches and turns back.")
        self.play(Write(eq[3]), Write(eq[4]))
        self.caption("The exponent on each factor tells cross or bounce.", color=HI, wait=2.5)
        self.ending("What power is on each factor of yours?")
