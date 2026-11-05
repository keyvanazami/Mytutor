import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-string-substring",
    "title": "String indexes, substring and immutable Strings",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 1: Using Objects and Methods",
    "ced_topics": ["1.15"],
    "concept": "String characters are indexed from 0 to length() − 1, substring(a, b) returns the characters from index a up to but not including b, and String methods never change the original String: they return a new one",
    "description": "The letters of \"COMPUTER\" sit in cells numbered 0 to 7; substring(2, 5) brackets indexes 2, 3, 4 and stops before 5, giving \"MPU\" (5 − 2 = 3 characters); then s.toLowerCase() creates a new String \"computer\" while s still points at \"COMPUTER\" until s = s.toLowerCase() moves the arrow.",
    "tags": ["substring", "string index", "zero based index", "length minus one", "indexOf", "string immutable", "toLowerCase", "StringIndexOutOfBoundsException", "string methods java"],
    "aliases": ["why does substring stop one early", "what does substring(2, 5) return", "why didn't my string change"],
    "example": "String s = \"COMPUTER\"; s.substring(2, 5) is \"MPU\"; s.toLowerCase() makes \"computer\"",
}


class CsaStringSubstring(BoardScene):
    def construct(self):
        self.title("String indexes and substring")
        word = "COMPUTER"
        cells = VGroup(*[Square(0.95, stroke_color=C1, stroke_width=3, fill_color=C1, fill_opacity=0.12)
                         for _ in word]).arrange(RIGHT, buff=0)
        cells.move_to([0.6, 1.7, 0])
        letters = VGroup(*[Text(ch, font="monospace", font_size=40, color=CHALK).move_to(c) for ch, c in zip(word, cells)])
        idx = VGroup(*[T(str(i), SMALL, GREY_A).next_to(c, DOWN, buff=0.12) for i, c in enumerate(cells)])
        svar = VGroup(Rectangle(width=0.9, height=0.75, stroke_color=C2, stroke_width=3), T("s", MID, C2))
        svar[1].next_to(svar[0], LEFT, buff=0.2)
        svar.move_to([-5.6, 1.7, 0])
        sdot = Dot(svar[0].get_center(), color=C2)
        sar = Arrow(sdot.get_center(), cells.get_left(), buff=0.05, color=C2, stroke_width=4)
        self.play(FadeIn(svar), FadeIn(sdot), GrowArrow(sar), FadeIn(cells), Write(letters), run_time=1.2)
        self.play(LaggedStart(*[FadeIn(i, shift=UP * 0.1) for i in idx], lag_ratio=0.08), run_time=0.9)
        self.caption("Indexes start at 0 and end at length() − 1 = 7.", wait=1.2)

        call = Text("s.substring(2, 5)", font="monospace", font_size=34, color=HI).move_to([-3.2, 0.0, 0])
        self.play(Write(call), run_time=0.8)
        pick = SurroundingRectangle(VGroup(*cells[2:5]), color=HI, buff=0.06, stroke_width=5)
        stop = Line(cells[5].get_corner(UL) + UP * 0.25, cells[5].get_corner(DL) + DOWN * 0.55, color=C3, stroke_width=6)
        stoplab = T("stop before 5", SMALL, C3).next_to(stop, UP, buff=0.1)
        self.play(Create(pick), idx[2].animate.set_color(HI), idx[3].animate.set_color(HI), idx[4].animate.set_color(HI),
                  run_time=0.8)
        self.play(Create(stop), FadeIn(stoplab), run_time=0.6)
        self.caption("substring(2, 5) starts at 2 and stops before 5.", wait=1.0)
        res = VGroup(*[letters[i].copy() for i in range(2, 5)])
        self.play(res.animate.arrange(RIGHT, buff=0.1).next_to(call, RIGHT, buff=0.8).set_color(HI), run_time=1.0)
        eq = T("→", MID, HI).move_to((call.get_right() + res.get_left()) / 2)
        cnt = T("5 − 2 = 3 characters", SMALL, HI).next_to(res, RIGHT, buff=0.5)
        self.play(FadeIn(eq), FadeIn(cnt), run_time=0.6)
        self.caption("It has 5 − 2 = 3 characters: \"MPU\".", wait=1.2)

        self.play(FadeOut(VGroup(call, res, eq, cnt, pick, stop, stoplab)), *[i.animate.set_color(GREY_A) for i in idx[2:5]],
                  run_time=0.6)
        call2 = Text("s.toLowerCase();", font="monospace", font_size=34, color=CHALK).move_to([1.0, -0.15, 0])
        newstr = VGroup(*[Square(0.95, stroke_color=C3, stroke_width=3, fill_color=C3, fill_opacity=0.12)
                          for _ in word]).arrange(RIGHT, buff=0).move_to([0.6, -1.6, 0])
        newlet = VGroup(*[Text(ch, font="monospace", font_size=40, color=CHALK).move_to(c)
                          for ch, c in zip(word.lower(), newstr)])
        self.play(Write(call2), run_time=0.7)
        self.play(TransformFromCopy(cells, newstr), TransformFromCopy(letters, newlet), run_time=1.0)
        self.caption("Strings are immutable: it builds a new String.", wait=1.0)
        self.play(Indicate(letters, color=C2), run_time=0.8)
        call3 = Text("s = s.toLowerCase();", font="monospace", font_size=34, color=HI).move_to(call2, aligned_edge=LEFT)
        self.play(Transform(call2, call3), run_time=0.6)
        sar2 = Arrow(sdot.get_center(), newstr.get_left(), buff=0.05, color=C2, stroke_width=4)
        self.play(Transform(sar, sar2), run_time=0.9)
        self.caption("Only s = s.toLowerCase(); moves s to the new one.", wait=1.4)
        self.ending("Which index does your substring stop before?")
