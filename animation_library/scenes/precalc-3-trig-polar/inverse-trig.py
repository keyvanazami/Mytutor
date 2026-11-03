import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "inverse-trig",
    "title": "Inverse trig functions and restricted domains",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 3: Trigonometric and polar functions",
    "ced_topics": ["P 3.9", "P 3.10"],
    "concept": "inverse trig functions: sine is not one-to-one, so arcsin uses only −π/2 to π/2; arcsin gives one angle, while solving sin θ = k has more solutions found by symmetry and the period",
    "description": "The horizontal line y = 1/2 hits sin x many times; restricting to [−π/2, π/2] keeps one piece that reflects into arcsin x. Then sin θ = 1/2 is solved: θ = π/6 and π − π/6 = 5π/6, plus multiples of 2π.",
    "tags": ["inverse trig", "arcsin", "arccos", "arctan", "restricted domain", "solving trig equations", "general solution", "principal value", "one-to-one"],
    "aliases": ["sin inverse", "why only one answer from arcsin", "solve sin x = 1/2"],
    "example": "sin θ = 1/2",
}


class InverseTrig(BoardScene):
    def construct(self):
        self.title("Inverse trig: pick one piece")
        ax = Axes(x_range=[-2 * PI, 2 * PI, PI / 2], y_range=[-1.5, 1.5, 1], x_length=11, y_length=2.8,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(UP * 0.8)
        s = ax.plot(np.sin, x_range=[-2 * PI, 2 * PI], color=C1, stroke_width=3)
        h = DashedLine(ax.c2p(-2 * PI, 0.5), ax.c2p(2 * PI, 0.5), color=C3)
        self.play(Create(ax), Create(s), run_time=1.5)
        self.play(Create(h))
        hits = VGroup(*[Dot(ax.c2p(x, 0.5), color=C3) for x in (PI / 6 - 2 * PI, 5 * PI / 6 - 2 * PI, PI / 6, 5 * PI / 6)])
        self.play(FadeIn(hits))
        self.caption("sin x = 1/2 at many x: sine isn't one-to-one.")
        piece = ax.plot(np.sin, x_range=[-PI / 2, PI / 2], color=HI, stroke_width=6)
        self.play(Create(piece), s.animate.set_stroke(opacity=0.3))
        self.caption("arcsin uses only −π/2 to π/2: one answer, π/6.")
        work = VGroup(T("sin θ = 1/2", MID), T("θ = arcsin(1/2) = π/6", MID, HI),
                      T("also π − π/6 = 5π/6 (same height)", MID, C2), T("+ 2πk for every turn", MID, C4)).arrange(DOWN, aligned_edge=LEFT, buff=0.22).shift(DOWN * 2.1)
        for w in work:
            self.play(Write(w), run_time=0.8)
            self.wait(0.5)
        self.caption("Calculator gives one angle; symmetry and period give the rest.", color=HI, wait=2.5)
        self.ending("Which interval does your problem ask for?")
