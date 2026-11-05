import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-parallel-currents",
    "title": "Force between two parallel currents",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 12: Magnetic Fields and Electromagnetism",
    "ced_topics": ["12.2", "12.3"],
    "concept": "One current's magnetic field B = μ₀I₁/(2πd) pushes on the other current with F = I₂LB, so parallel currents attract and antiparallel currents repel, with F/L = μ₀I₁I₂/(2πd)",
    "description": "Two vertical wires 5 cm apart both carry 10 A upward. Wire 1's field is drawn as ⊙ on its left and ⊗ on its right, so at wire 2 it points into the page; I₂L × B points left, toward wire 1, and the wires are pulled together with F/L = 4 × 10⁻⁴ N/m. Then wire 2's current is reversed, the force arrows flip and the wires push apart.",
    "tags": ["force between parallel wires", "parallel currents attract", "antiparallel currents repel", "F = I L B", "magnetic force on a current-carrying wire", "F/L = mu0 I1 I2 / 2 pi d", "right-hand rule force", "field of a straight wire", "into and out of the page"],
    "aliases": ["do parallel currents attract or repel", "how do I find the force between two wires", "why do wires with the same current direction attract"],
    "example": "I₁ = I₂ = 10 A, d = 0.05 m: F/L = 4 × 10⁻⁴ N/m",
}


def odot(p, s=0.16, col=C1):
    return VGroup(Circle(radius=s, color=col, stroke_width=3), Dot(radius=0.045, color=col)).move_to(p)


def otimes(p, s=0.16, col=C1):
    c = Circle(radius=s, color=col, stroke_width=3)
    d = s * 0.7
    return VGroup(c, Line([-d, -d, 0], [d, d, 0], color=col, stroke_width=3), Line([-d, d, 0], [d, -d, 0], color=col, stroke_width=3)).move_to(p)


class EmParallelCurrents(BoardScene):
    def construct(self):
        self.title("Force between parallel currents")
        x1, x2, y0, y1 = -4.6, -1.8, -2.4, 2.4
        w1 = Line([x1, y0, 0], [x1, y1, 0], color=C3, stroke_width=7)
        w2 = Line([x2, y0, 0], [x2, y1, 0], color=C3, stroke_width=7)
        a1 = Arrow([x1 - 0.45, -0.6, 0], [x1 - 0.45, 0.6, 0], buff=0, color=C3, stroke_width=6)
        a2 = Arrow([x2 + 0.45, -0.6, 0], [x2 + 0.45, 0.6, 0], buff=0, color=C3, stroke_width=6)
        l1 = T("I₁", SMALL, C3).next_to(a1, LEFT, buff=0.1)
        l2 = T("I₂", SMALL, C3).next_to(a2, RIGHT, buff=0.1)
        self.play(Create(w1), Create(w2), GrowArrow(a1), GrowArrow(a2), Write(l1), Write(l2), run_time=1.2)
        dd = DoubleArrow([x1, -2.0, 0], [x2, -2.0, 0], buff=0, color=GREY_A, stroke_width=3, tip_length=0.15)
        dl = T("d = 5 cm", 24, GREY_A).next_to(dd, UP, buff=0.08)
        self.play(GrowFromCenter(dd), Write(dl))
        self.caption("Both carry 10 A upward, 5 cm apart.", wait=0.6)
        left = VGroup(*[odot([x1 - 0.95, y, 0]) for y in (-1.5, 1.4)])
        right = VGroup(*[otimes([x1 + d, y, 0]) for d in (0.8, 2.1) for y in (1.4, 0.4, -1.0)])
        self.play(LaggedStart(*[FadeIn(m, scale=0.5) for m in [*left, *right]], lag_ratio=0.08), run_time=1.2)
        self.caption("Wire 1's field: out (⊙) on its left, in (⊗) on its right.", color=C1, wait=1.0)
        F2 = Arrow([x2, 1.9, 0], [x2 - 1.1, 1.9, 0], buff=0, color=HI, stroke_width=8)
        F1 = Arrow([x1, 1.9, 0], [x1 + 1.1, 1.9, 0], buff=0, color=HI, stroke_width=8)
        self.play(GrowArrow(F2))
        self.caption("At wire 2: I₂L × B points left, toward wire 1.", color=HI, wait=0.8)
        self.play(GrowArrow(F1))
        panel = side_panel(T("B₁ = μ₀ I₁ / (2πd)", SMALL, C1), T("F = I₂ L B₁", SMALL),
                           T("F/L = μ₀ I₁ I₂ / (2πd)", SMALL, HI), T("= 4 × 10⁻⁴ N/m", SMALL, HI), center_x=3.8, width=5.0, top=2.4)
        self.play(Write(panel), run_time=1.6)
        both = VGroup(w1, a1, l1, F1)
        self.play(both.animate.shift(RIGHT * 0.2), VGroup(w2, a2, l2, F2).animate.shift(LEFT * 0.2), run_time=0.8)
        self.caption("Parallel currents attract.", color=HI, wait=0.8)
        a2r = Arrow([x2 + 0.25, 0.6, 0], [x2 + 0.25, -0.6, 0], buff=0, color=C3, stroke_width=6)
        F2r = Arrow([x2 - 0.2, 1.9, 0], [x2 + 0.9, 1.9, 0], buff=0, color=C4, stroke_width=8)
        F1r = Arrow([x1 + 0.2, 1.9, 0], [x1 - 0.9, 1.9, 0], buff=0, color=C4, stroke_width=8)
        self.play(ReplacementTransform(a2, a2r), ReplacementTransform(F2, F2r), ReplacementTransform(F1, F1r))
        self.caption("Reverse I₂: the forces flip and they repel.", color=C4, wait=1.4)
        self.ending("Are the currents in your problem parallel or opposite?")
