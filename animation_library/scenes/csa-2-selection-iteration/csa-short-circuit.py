import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-short-circuit",
    "title": "Short-circuit evaluation of && and ||",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 2: Selection and Iteration",
    "ced_topics": ["2.5"],
    "concept": "Java evaluates && and || left to right and stops as soon as the answer is known: a false left side makes && false and a true left side makes || true without evaluating the right side",
    "description": "With x = 0, the condition x != 0 && 10 / x > 2 evaluates the left side to false, so the right side is greyed out and never runs (no division by zero); swapping the order makes 10 / x run first and throw an ArithmeticException; with x == 0 || 10 / x > 2 a true left side also skips the right side.",
    "tags": ["short circuit evaluation", "&& and ||", "compound boolean expression", "logical and", "logical or", "division by zero guard", "ArithmeticException", "order of conditions", "null check first"],
    "aliases": ["why doesn't this crash when x is 0", "does java check both sides of &&", "what is short circuiting"],
    "example": "int x = 0; x != 0 && 10 / x > 2 is false without dividing",
}


def mono(s, color=CHALK, size=34):
    return Text(s, font="monospace", font_size=size, color=color)


class CsaShortCircuit(BoardScene):
    def construct(self):
        self.title("Short-circuit && and ||")
        xv = mono("int x = 0;", C1).move_to([0, 2.2, 0])
        self.play(FadeIn(xv), run_time=0.5)
        left = mono("x != 0", C1)
        op = mono("&&", HI)
        right = mono("10 / x > 2", C1)
        expr = VGroup(left, op, right).arrange(RIGHT, buff=0.4).move_to([0, 1.0, 0])
        lb = SurroundingRectangle(left, color=C1, buff=0.15)
        rbx = SurroundingRectangle(right, color=C1, buff=0.15)
        self.play(Write(expr), Create(lb), Create(rbx), run_time=1.0)
        self.caption("&& looks at its left side first.", wait=0.6)
        lres = T("false", MID, C3).next_to(lb, DOWN, buff=0.6)
        la = Arrow(lb.get_bottom(), lres.get_top(), buff=0.08, color=C3, stroke_width=5)
        self.play(GrowArrow(la), FadeIn(lres), run_time=0.7)
        self.caption("0 != 0 is false, so the && is already false.", wait=1.0)
        skip = T("never runs", MID, GREY_B).next_to(rbx, DOWN, buff=0.6)
        self.play(VGroup(right, rbx).animate.set_opacity(0.3), Cross(right, stroke_color=GREY_B, stroke_width=5).animate.set_opacity(0.8),
                  FadeIn(skip), run_time=0.8)
        whole = T("whole condition: false, and no crash", MID, C2).move_to([0, -1.2, 0])
        self.play(FadeIn(whole, shift=UP * 0.2), run_time=0.6)
        self.caption("Java skips the right side: no division by zero.", wait=1.2)

        self.play(*[FadeOut(m) for m in self.mobjects if m not in (self._title, self._caption, xv)], run_time=0.5)
        r2 = mono("10 / x > 2", C3)
        o2 = mono("&&", HI)
        l2 = mono("x != 0", C1)
        expr2 = VGroup(r2, o2, l2).arrange(RIGHT, buff=0.4).move_to([0, 1.0, 0])
        self.play(Write(expr2), run_time=0.8)
        boom = T("10 / 0  →  ArithmeticException", MID, C3).move_to([0, -0.3, 0])
        ar = Arrow(r2.get_bottom(), boom.get_top() + LEFT * 1.5, buff=0.1, color=C3, stroke_width=5)
        self.play(GrowArrow(ar), FadeIn(boom), Flash(r2, color=C3), run_time=0.9)
        self.caption("Swap the order and 10 / x runs first: it crashes.", wait=1.2)

        o3 = mono("x == 0 || 10 / x > 2", C1).move_to([0, -1.5, 0])
        self.play(Write(o3), run_time=0.8)
        tag = T("true → right side skipped", MID, C2).next_to(o3, DOWN, buff=0.3)
        self.play(o3[0:4].animate.set_color(C2), o3[6:].animate.set_opacity(0.3), FadeIn(tag), run_time=0.8)
        self.caption("With ||, a true left side skips the right side.", wait=1.6)
        self.ending("Which side of your && or || is evaluated first?")
