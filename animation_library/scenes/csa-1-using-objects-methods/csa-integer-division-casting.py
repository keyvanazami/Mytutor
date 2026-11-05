import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-integer-division-casting",
    "title": "Integer division, the % operator and casting",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 1: Using Objects and Methods",
    "ced_topics": ["1.3", "1.5"],
    "concept": "Dividing two ints gives an int (the decimal part is dropped), % gives the remainder, casting an operand to double before dividing keeps the decimal, and casting a double to int truncates toward zero",
    "description": "Seven dots are grouped in twos: three full groups give 7 / 2 = 3 and the one left over gives 7 % 2 = 1; then (double) 7 / 2 gives 3.5 on a number line, (double)(7 / 2) gives only 3.0 because the division already happened, and (int) 3.99 slides back to 3.",
    "tags": ["integer division", "modulus operator", "remainder %", "casting int double", "(double) cast", "(int) cast truncates", "int divided by int", "decimal lost", "type conversion java"],
    "aliases": ["why does 7 / 2 give 3 in java", "how to get a decimal answer from int division", "what does % do"],
    "example": "7 / 2 = 3, 7 % 2 = 1, (double) 7 / 2 = 3.5, (double)(7 / 2) = 3.0, (int) 3.99 = 3",
}


def mono(s, color=CHALK, size=30):
    return Text(s, font="monospace", font_size=size, color=color)


class CsaIntegerDivisionCasting(BoardScene):
    def construct(self):
        self.title("Integer division and casting")
        dots = VGroup(*[Dot(radius=0.17, color=C1) for _ in range(7)]).arrange(RIGHT, buff=0.32)
        dots.move_to([-3.6, 1.9, 0])
        lab7 = T("7 things", SMALL, GREY_A).next_to(dots, UP, buff=0.2)
        self.play(LaggedStart(*[FadeIn(d, scale=0.5) for d in dots], lag_ratio=0.1), FadeIn(lab7), run_time=1.0)
        targets = [-5.9, -5.45, -4.5, -4.05, -3.1, -2.65, -1.4]
        self.play(*[d.animate.move_to([x, 1.3, 0]) for d, x in zip(dots, targets)], FadeOut(lab7), run_time=0.9)
        groups = VGroup(*[SurroundingRectangle(VGroup(dots[2 * k], dots[2 * k + 1]), buff=0.15, color=C2,
                                               corner_radius=0.1) for k in range(3)])
        glabs = VGroup(*[T("2", SMALL, C2).next_to(g, DOWN, buff=0.12) for g in groups])
        self.play(LaggedStart(*[Create(g) for g in groups], lag_ratio=0.2), FadeIn(glabs), run_time=1.0)
        r1 = mono("7 / 2   → 3", C2).move_to([1.9, 2.2, 0])
        self.play(Write(r1), run_time=0.8)
        self.caption("int / int is an int: how many whole 2s fit in 7.", wait=1.2)
        self.play(dots[6].animate.set_color(C3).scale(1.3), run_time=0.5)
        r2 = mono("7 % 2   → 1", C3).next_to(r1, DOWN, buff=0.3, aligned_edge=LEFT)
        self.play(Write(r2), run_time=0.7)
        self.caption("The leftover is the remainder: 7 % 2 is 1.", wait=1.2)

        nl, nums = number_line(0, 4, 1, length=10, size=24)
        VGroup(nl, nums).move_to([0, -1.7, 0])
        self.play(Create(nl), FadeIn(nums), run_time=0.8)
        r3 = mono("(double) 7 / 2   → 3.5", C1).next_to(r2, DOWN, buff=0.3, aligned_edge=LEFT)
        p35 = Dot(nl.n2p(3.5), radius=0.12, color=C1)
        l35 = T("3.5", SMALL, C1).next_to(p35, UP, buff=0.15)
        self.play(Write(r3), FadeIn(p35, scale=2), FadeIn(l35), run_time=0.9)
        self.caption("Cast an operand first: (double) 7 / 2 is 3.5.", wait=1.2)
        r4 = mono("(double)(7 / 2)  → 3.0", C4).next_to(r3, DOWN, buff=0.3, aligned_edge=LEFT)
        p3 = Dot(nl.n2p(3), radius=0.12, color=C4)
        self.play(Write(r4), FadeIn(p3, scale=2), run_time=0.9)
        self.caption("Casting after dividing is too late: 3 becomes 3.0.", wait=1.3)

        r5 = mono("(int) 3.99       → 3", HI).next_to(r4, DOWN, buff=0.3, aligned_edge=LEFT)
        p399 = Dot(nl.n2p(3.99), radius=0.12, color=HI)
        self.play(Write(r5), FadeIn(p399, scale=2), run_time=0.8)
        chop = CurvedArrow(nl.n2p(3.99) + DOWN * 0.15, nl.n2p(3) + DOWN * 0.15, angle=-TAU / 4, color=HI)
        chop.shift(DOWN * 0.45)
        self.play(Create(chop), p399.animate.move_to(nl.n2p(3)), run_time=1.0)
        self.caption("(int) chops off the decimal: (int) 3.99 is 3.", wait=1.5)
        self.ending("Are both operands ints at that step of your code?")
