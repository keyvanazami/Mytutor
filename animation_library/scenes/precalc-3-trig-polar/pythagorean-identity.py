import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "pythagorean-identity",
    "title": "The Pythagorean identity",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 3: Trigonometric and polar functions",
    "ced_topics": ["P 3.12"],
    "concept": "sin²θ + cos²θ = 1 is the Pythagorean theorem on the unit circle; dividing gives 1 + tan²θ = sec²θ; using identities to rewrite and simplify",
    "description": "The right triangle inside the unit circle with legs cos θ and sin θ and hypotenuse 1 shows sin² + cos² = 1 for every angle; squares on the legs change size but always add to 1.",
    "tags": ["pythagorean identity", "trig identities", "sin squared plus cos squared", "unit circle", "simplify trig expressions", "sec", "tan squared"],
    "aliases": ["sin^2 + cos^2 = 1", "prove a trig identity", "1 + tan^2 = sec^2"],
    "example": "sin²θ + cos²θ = 1",
}


class PythagoreanIdentity(BoardScene):
    def construct(self):
        self.title("sin²θ + cos²θ = 1")
        c = LEFT * 3 + DOWN * 0.5
        R = 2.4
        circ = Circle(radius=R, color=GREY_B).move_to(c)
        self.play(Create(circ))
        th = ValueTracker(0.6)
        P = lambda: c + R * np.array([np.cos(th.get_value()), np.sin(th.get_value()), 0])
        tri = always_redraw(lambda: VGroup(
            Line(c, [P()[0], c[1], 0], color=C2, stroke_width=5),
            Line([P()[0], c[1], 0], P(), color=C3, stroke_width=5),
            Line(c, P(), color=CHALK, stroke_width=4)))
        labs = always_redraw(lambda: VGroup(
            T("cos θ", SMALL, C2).next_to(Line(c, [P()[0], c[1], 0]), DOWN, buff=0.1),
            T("sin θ", SMALL, C3).next_to(Line([P()[0], c[1], 0], P()), RIGHT, buff=0.1),
            T("1", SMALL).move_to((c + P()) / 2 + UP * 0.25 + LEFT * 0.15)))
        read = always_redraw(lambda: side_panel(
            T(f"cos²θ = {np.cos(th.get_value()) ** 2:.3f}", MID, C2),
            T(f"sin²θ = {np.sin(th.get_value()) ** 2:.3f}", MID, C3),
            T("sum = 1.000", MID, HI), center_x=3.8))
        self.add(tri, labs, read)
        self.caption("Legs cos θ and sin θ, hypotenuse 1: Pythagoras!", wait=1.5)
        self.play(th.animate.set_value(1.3), run_time=2.5)
        self.play(th.animate.set_value(0.25), run_time=2.5)
        self.caption("The pieces change, the sum never does.")
        more = side_panel(T("÷ cos²θ:  tan²θ + 1 = sec²θ", MID, C4), top=-1.0, center_x=3.8)
        self.play(Write(more))
        self.caption("Swap sin² for 1 − cos² (or back) to simplify.", color=HI, wait=2.5)
        self.ending("Can you spot sin² or cos² to replace in yours?")
