import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csp-overflow-rounding",
    "title": "Overflow and round-off errors from a fixed number of bits",
    "courses": ["AP Computer Science Principles"],
    "unit": "CSP 2: Data",
    "ced_topics": ["2.1"],
    "concept": "When a fixed number of bits is used, a value too large to fit causes an overflow error, and real numbers that cannot be stored exactly are approximated, causing round-off errors",
    "description": "A 4-bit register holds 1111 = 15; adding 1 sends a carry rippling left through every bit, the last carry falls off the end with no bit to hold it, and the register reads 0000 = 0, an overflow error; then 0.1 + 0.2 is shown giving 0.30000000000000004 because those decimals are stored as approximations.",
    "tags": ["overflow error", "round-off error", "rounding error", "fixed number of bits", "limited bits", "carry", "floating point", "0.1 + 0.2", "range of values"],
    "aliases": ["what is an overflow error", "why does 0.1 + 0.2 not equal 0.3", "what happens when a number is too big for its bits"],
    "example": "4 bits: 1111 (15) + 1 → 0000; 0.1 + 0.2 → 0.30000000000000004",
}


class CspOverflowRounding(BoardScene):
    def construct(self):
        self.title("Overflow and round-off errors")
        cells = VGroup(*[Square(1.1, stroke_color=C1, stroke_width=3, fill_color=C1, fill_opacity=0.12)
                         for _ in range(4)]).arrange(RIGHT, buff=0.1).move_to([0.6, 0.9, 0])
        pv = VGroup(*[T(str(p), SMALL, GREY_A).next_to(c, UP, buff=0.6) for p, c in zip([8, 4, 2, 1], cells)])
        digs = [Text("1", font="monospace", font_size=48).move_to(c) for c in cells]
        lab = T("4 bits", MID, C1).next_to(cells, LEFT, buff=0.5)
        dec = T("= 15", MID, C2).next_to(cells, RIGHT, buff=0.4)
        self.play(Create(cells), FadeIn(pv), FadeIn(lab), *[FadeIn(d) for d in digs], FadeIn(dec), run_time=1.0)
        self.caption("4 bits can hold 0 to 15. Now add 1.", wait=0.6)
        plus = T("+ 1", MID, HI).next_to(cells[3], DOWN, buff=0.3)
        self.play(FadeIn(plus, shift=UP * 0.2), run_time=0.4)
        carry = T("1", MID, HI)
        for k in (3, 2, 1, 0):
            z = Text("0", font="monospace", font_size=48, color=C3).move_to(cells[k])
            self.play(Transform(digs[k], z), cells[k].animate.set_fill(C3, 0.25), run_time=0.35)
            dest = cells[k - 1].get_top() + UP * 0.25 if k else cells[0].get_left() + LEFT * 0.7 + UP * 0.25
            c = carry.copy().move_to(cells[k].get_top() + UP * 0.25)
            if k == 3:
                self.play(FadeOut(plus), run_time=0.2)
            self.play(c.animate.move_to(dest), run_time=0.35)
            if k:
                self.play(FadeOut(c), run_time=0.15)
            else:
                lost = c
        self.play(FadeOut(lab), run_time=0.3)
        self.play(lost.animate.shift(DOWN * 1.1).set_color(C3).set_opacity(0.6), run_time=0.7)
        nob = T("carry lost: no 5th bit", SMALL, C3).next_to(lost, DOWN, buff=0.15)
        self.play(FadeIn(nob), Transform(dec, T("= 0 ?!", MID, C3).move_to(dec, aligned_edge=LEFT)), run_time=0.6)
        self.caption("15 + 1 needs a 5th bit, so it wraps to 0: overflow.", wait=1.2)

        sep = Line([-6, -0.9, 0], [6, -0.9, 0], color=GREY_D, stroke_width=2)
        q = Text("0.1 + 0.2", font="monospace", font_size=40, color=CHALK).move_to([-3.4, -1.7, 0])
        a = Text("0.30000000000000004", font="monospace", font_size=40, color=C3).move_to([2.6, -1.7, 0])
        arr = Arrow(q.get_right(), a.get_left(), buff=0.25, color=GREY_A, stroke_width=4)
        self.play(Create(sep), Write(q), run_time=0.7)
        self.play(GrowArrow(arr), Write(a), run_time=1.0)
        note = T("0.1 and 0.2 are stored as close approximations", SMALL, GREY_A).move_to([0, -2.5, 0])
        self.play(FadeIn(note), run_time=0.5)
        self.caption("Limited bits also round real numbers: round-off error.", wait=1.5)
        self.ending("Could your value need more bits than it has?")
