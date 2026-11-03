import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "polynomial-end-behavior",
    "title": "End behavior of polynomials",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 1: Polynomial and rational functions",
    "ced_topics": ["P 1.6"],
    "concept": "end behavior of a polynomial is set by its leading term: degree even or odd and the sign of the leading coefficient decide where the arms point",
    "description": "Four panels for x², −x², x³, −x³ show the arm directions; then x³ − 4x is zoomed out until it looks just like x³, because the leading term dominates for large |x|.",
    "tags": ["end behavior", "polynomial", "leading term", "leading coefficient", "degree", "even degree", "odd degree", "as x goes to infinity"],
    "aliases": ["what happens to the graph at the ends", "leading coefficient test"],
    "example": "x³ − 4x vs x³",
}


class PolynomialEndBehavior(BoardScene):
    def construct(self):
        self.title("End behavior: the leading term wins")
        panels = VGroup()
        for fn, lab in ((lambda x: x * x, "x²"), (lambda x: -x * x, "−x²"), (lambda x: x ** 3, "x³"), (lambda x: -x ** 3, "−x³")):
            ax = Axes(x_range=[-1.6, 1.6, 1], y_range=[-2.5, 2.5, 1], x_length=2.6, y_length=2.4,
                      axis_config={"color": GREY_B, "include_tip": False, "stroke_width": 1.5})
            g = ax.plot(fn, x_range=[-1.55, 1.55] if "²" in lab else [-1.35, 1.35], color=C1, stroke_width=3)
            panels.add(VGroup(ax, g, T(lab, MID, HI).next_to(ax, DOWN, buff=0.1)))
        panels.arrange(RIGHT, buff=0.4).shift(UP * 0.6)
        self.play(LaggedStart(*[FadeIn(p) for p in panels], lag_ratio=0.3), run_time=2.5)
        self.caption("Even degree: both arms the same way. Odd: opposite ways.")
        self.caption("A negative leading coefficient flips them.", wait=1.5)
        self.play(FadeOut(panels))
        ax = Axes(x_range=[-3, 3, 1], y_range=[-8, 8, 4], x_length=7, y_length=4.4,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(DOWN * 0.3)
        a = ax.plot(lambda x: x ** 3 - 4 * x, x_range=[-2.7, 2.7], color=C1, stroke_width=4)
        b = ax.plot(lambda x: x ** 3, x_range=[-2, 2], color=C3, stroke_width=3)
        leg = VGroup(T("x³ − 4x", MID, C1), T("x³", MID, C3)).arrange(DOWN, aligned_edge=LEFT).to_corner(UR, buff=0.5).shift(DOWN * 0.7)
        self.play(Create(ax), Create(a), Create(b), FadeIn(leg))
        self.caption("Up close they differ…", wait=1)
        ax2 = Axes(x_range=[-30, 30, 10], y_range=[-20000, 20000, 10000], x_length=7, y_length=4.4,
                   axis_config={"color": GREY_B, "include_tip": False}).shift(DOWN * 0.3)
        a2 = ax2.plot(lambda x: x ** 3 - 4 * x, x_range=[-27, 27], color=C1, stroke_width=4)
        b2 = ax2.plot(lambda x: x ** 3, x_range=[-27, 27], color=C3, stroke_width=3)
        self.play(ReplacementTransform(ax, ax2), ReplacementTransform(a, a2), ReplacementTransform(b, b2), run_time=2)
        self.caption("…zoomed out, the leading term x³ is all that shows.", color=HI, wait=2.5)
        self.ending("What is the leading term of yours?")
