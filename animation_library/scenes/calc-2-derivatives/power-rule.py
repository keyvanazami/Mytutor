import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "power-rule",
    "title": "The power rule",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 2: Differentiation, definition and basic rules",
    "ced_topics": ["2.5", "2.6"],
    "concept": "the power rule d/dx xⁿ = n xⁿ⁻¹: bring the exponent down and subtract one",
    "description": "A growing square of side x gains two thin strips (2x·dx), and a cube gains three faces (3x²·dx), showing where the n in n xⁿ⁻¹ comes from; then the rule is applied to x⁵ and x^(1/2).",
    "tags": ["power rule", "derivative", "exponent", "polynomial", "basic derivative rules", "x to the n"],
    "aliases": ["bring the exponent down", "derivative of x squared", "derivative of a polynomial"],
    "example": "x², x³, x⁵, √x",
}


class PowerRule(BoardScene):
    def construct(self):
        self.title("The power rule")
        sq = Square(2.4, color=C1, fill_opacity=0.25).shift(LEFT * 3.5 + DOWN * 0.2)
        lab = T("x²", BIG, C1).move_to(sq)
        side = T("x", SMALL).next_to(sq, DOWN, buff=0.1)
        self.play(Create(sq), Write(lab), FadeIn(side))
        self.caption("Grow the side x by a tiny dx. How much area is new?", wait=1)
        r = Rectangle(width=0.3, height=2.4, color=C3, fill_opacity=0.6).next_to(sq, RIGHT, buff=0)
        t = Rectangle(width=2.4, height=0.3, color=C3, fill_opacity=0.6).next_to(sq, UP, buff=0)
        c = Square(0.3, color=GREY_B, fill_opacity=0.3).next_to(r, UP, buff=0)
        self.play(FadeIn(r), FadeIn(t), FadeIn(c))
        self.caption("Two strips of x·dx (the tiny corner hardly counts).")
        eq1 = T("d(x²) ≈ 2x · dx", BIG, HI).shift(RIGHT * 2.6 + UP * 1.2)
        self.play(Write(eq1))
        eq2 = T("cube: 3 faces → 3x²", MID, C2).next_to(eq1, DOWN, buff=0.6)
        self.play(Write(eq2))
        self.wait(1.5)
        self.clear_board()
        rule = T("d/dx  xⁿ  =  n · xⁿ⁻¹", BIG, HI).shift(UP * 1.3)
        self.play(Write(rule))
        self.caption("Bring the exponent down, then subtract one.", wait=1.5)
        ex = VGroup(
            T("x⁵   →   5x⁴", MID),
            T("x^(1/2)   →   (1/2) x^(−1/2)", MID),
            T("x^(−1)   →   −1 · x^(−2)", MID),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.35).next_to(rule, DOWN, buff=0.6)
        for e in ex:
            self.play(Write(e), run_time=1)
            self.wait(0.8)
        self.caption("Rewrite roots and fractions as powers first.", color=HI, wait=2)
        self.ending("Can you write your term as x to a power?")
