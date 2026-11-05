import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-coulomb-inverse-square",
    "title": "Coulomb's law: the electric force falls off as 1/r²",
    "courses": ["AP Physics 2"],
    "unit": "Phys 10: Electric Force, Field, and Potential",
    "ced_topics": ["10.1"],
    "concept": "The electric force between two point charges is F = k|q1q2|/r², equal and opposite on the two charges; doubling the distance cuts it to one quarter",
    "description": "Two +2 μC charges 0.3 m apart push each other away with equal 0.40 N arrows. One charge slides to 0.6 m and both arrows shrink to 0.10 N (one quarter), then to 0.9 m and 0.044 N (one ninth). Finally one charge turns negative and the same-size arrows flip to point toward each other.",
    "tags": ["Coulomb's law", "electric force", "inverse square law", "point charges", "k = 9 × 10⁹", "distance doubled force quartered", "attraction and repulsion", "Newton's third law electric", "like charges repel", "electrostatic force"],
    "aliases": ["what happens to the electric force if the distance doubles", "how do I use Coulomb's law", "do both charges feel the same force"],
    "example": "q1 = q2 = +2 μC at 0.3 m (0.40 N), 0.6 m (0.10 N), 0.9 m (0.044 N)",
}


class P2CoulombInverseSquare(BoardScene):
    def construct(self):
        self.title("Coulomb's law: 1/r²")
        r = ValueTracker(0.3)
        sign = ValueTracker(1)
        x1, y = -4.4, 1.0
        sc = 6.0  # screen units per metre

        def x2():
            return x1 + sc * r.get_value()

        def F():
            return 9e9 * 2e-6 * 2e-6 / r.get_value() ** 2

        def charge(x, s):
            col = C3 if s > 0 else C1
            c = Circle(radius=0.32, color=col, stroke_width=3).set_fill(col, 0.5).move_to([x, y, 0])
            return VGroup(c, T("+" if s > 0 else "−", MID).move_to(c))
        q1 = charge(x1, 1)
        q2 = always_redraw(lambda: charge(x2(), sign.get_value()))
        L = lambda: F() * 4.5

        def arrows():
            s = sign.get_value()
            a1 = Arrow([x1, y, 0], [x1 - s * L(), y, 0], buff=0, color=HI, stroke_width=6,
                       max_tip_length_to_length_ratio=0.3, max_stroke_width_to_length_ratio=12)
            a2 = Arrow([x2(), y, 0], [x2() + s * L(), y, 0], buff=0, color=HI, stroke_width=6,
                       max_tip_length_to_length_ratio=0.3, max_stroke_width_to_length_ratio=12)
            if s < 0:
                a1.shift(RIGHT * 0.35)
                a2.shift(LEFT * 0.35)
            else:
                a1.shift(LEFT * 0.35)
                a2.shift(RIGHT * 0.35)
            return VGroup(a1, a2)
        arr = always_redraw(arrows)
        ruler = always_redraw(lambda: VGroup(
            DoubleArrow([x1, y - 0.7, 0], [x2(), y - 0.7, 0], buff=0, color=GREY_A, stroke_width=3, tip_length=0.15),
            T(f"r = {r.get_value():.1f} m", SMALL, GREY_A).move_to([(x1 + x2()) / 2, y - 1.05, 0])))
        flab = always_redraw(lambda: T(f"F = {F():.2f} N" if F() >= 0.1 else f"F = {F():.3f} N", MID, HI)
                             .move_to([x2() + 0.2, y + 0.75, 0]))
        lab1 = T("+2 μC", SMALL, C3).next_to(q1, UP, buff=0.15)
        self.play(FadeIn(q1), FadeIn(q2), FadeIn(lab1), run_time=0.6)
        self.play(FadeIn(arr), FadeIn(ruler), FadeIn(flab))
        law = row(T("F = k", MID), frac("|q₁ q₂|", "r²", MID), buff=0.15).move_to([0, -1.8, 0])
        self.play(Write(law))
        self.caption("Two +2 μC charges 0.3 m apart repel: 0.40 N.", wait=1.0)
        self.caption("Equal and opposite forces on the two charges.", wait=1.2)
        self.play(r.animate.set_value(0.6), run_time=2)
        self.caption("Double the distance: the force drops to 1/4.", color=HI, wait=1.2)
        self.play(r.animate.set_value(0.9), run_time=1.6)
        self.caption("Triple it: only 1/9 of the force.", wait=1.0)
        self.play(r.animate.set_value(0.6), run_time=1.2)
        self.play(sign.animate.set_value(-1), run_time=0.6)
        self.caption("Make one negative: same 0.10 N, now attract.", color=C1, wait=1.5)
        self.ending("By what factor did r change in your problem? Square it.")
