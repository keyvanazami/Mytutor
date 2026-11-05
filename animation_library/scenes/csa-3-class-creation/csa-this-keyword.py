import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-this-keyword",
    "title": "The this keyword when a parameter shadows a field",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 3: Class Creation",
    "ced_topics": ["3.8", "3.9"],
    "concept": "When a parameter has the same name as an instance variable, the parameter hides the field inside the method; this refers to the current object, so this.x names the field",
    "description": "In new Point(7) the constructor parameter x holds 7 and the object's field x starts at 0; x = x draws an arrow from the parameter back onto itself and the field stays 0; changing the line to this.x = x draws the arrow from the parameter into the object's field, which becomes 7.",
    "tags": ["this keyword", "shadowing", "parameter same name as field", "this.x = x", "local variable scope", "instance variable not set", "current object", "constructor bug", "scope and access"],
    "aliases": ["why is my instance variable still 0", "what does this.x mean", "when do I need this in java"],
    "example": "class Point with private int x; constructor Point(int x) called with 7",
}


def jcode(lines, size=30):
    """code() with leading spaces kept as indentation."""
    g = code(lines, size=size)
    txt = g[1]
    one = Text("x", font="monospace", font_size=size).width
    adv = (Text("x" * 11, font="monospace", font_size=size).width - one) / 10
    for i, s in enumerate(lines):
        n = len(s) - len(s.lstrip(" "))
        if n:
            txt[i].shift(RIGHT * adv * n)
    bg = SurroundingRectangle(txt, buff=0.25, color=GREY_D, stroke_width=2, fill_color=BLACK, fill_opacity=0.25,
                              corner_radius=0.1)
    return VGroup(bg, txt)


class CsaThisKeyword(BoardScene):
    def goto(self, i, run_time=0.5):
        y = self.txt[i].get_center()[1]
        x = self.txt.get_center()[0]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.52, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([x, y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([x, y, 0]), run_time=run_time)

    def construct(self):
        self.title("The this keyword")
        lines = ["public class Point {", "    private int x;", "    public Point(int x) {", "        x = x;", "    }", "}",
                 "Point p = new Point(7);"]
        panel = jcode(lines, size=30).move_to([-3.4, 0.4, 0])
        self.txt = panel[1]
        self.bar = None
        self.play(FadeIn(panel), run_time=0.7)

        obj = RoundedRectangle(width=3.2, height=1.6, corner_radius=0.15, stroke_color=C3, stroke_width=3,
                               fill_color=C3, fill_opacity=0.12).move_to([3.9, 1.5, 0])
        otit = T("Point object (this)", SMALL, C3).next_to(obj.get_top(), DOWN, buff=0.12)
        fbox = Rectangle(width=1.1, height=0.7, stroke_color=C3, stroke_width=3).move_to(obj).shift(DOWN * 0.25 + RIGHT * 0.5)
        flab = T("field x", SMALL, C3).next_to(fbox, LEFT, buff=0.2)
        fval = T("0", MID).move_to(fbox)
        pbox = Rectangle(width=1.1, height=0.7, stroke_color=C2, stroke_width=3).move_to([4.4, -1.5, 0])
        plab = T("parameter x", SMALL, C2).next_to(pbox, LEFT, buff=0.2)
        pval = T("7", MID, C2).move_to(pbox)
        self.goto(6)
        self.play(FadeIn(VGroup(obj, otit, fbox, flab, fval), shift=LEFT * 0.3), run_time=0.8)
        self.goto(2)
        self.play(FadeIn(VGroup(pbox, plab, pval), shift=UP * 0.2), run_time=0.7)
        self.caption("Inside the constructor, x means the parameter.", wait=1.0)
        self.goto(3)
        loop = CurvedArrow(pbox.get_right() + UP * 0.2, pbox.get_right() + DOWN * 0.2, angle=-PI * 1.6, color=C2,
                           stroke_width=5)
        self.play(Create(loop), Indicate(pval, color=HI), run_time=1.0)
        self.caption("So x = x copies the parameter onto itself.", wait=1.0)
        same = T("still 0", SMALL, C3).next_to(fbox, DOWN, buff=0.15)
        self.play(FadeIn(same), Indicate(fval, color=C3), run_time=0.8)
        self.caption("The field x is never set: it stays 0.", wait=1.0)

        fixed = Text("this.x = x;", font="monospace", font_size=30, color=HI).move_to(self.txt[3], aligned_edge=LEFT)
        self.play(Transform(self.txt[3], fixed), FadeOut(loop), FadeOut(same), run_time=0.8)
        self.caption("this is the current object; this.x is its field.", wait=1.0)
        up = Arrow(pbox.get_top(), fbox.get_bottom(), buff=0.1, color=HI, stroke_width=6)
        self.play(GrowArrow(up), run_time=0.8)
        self.play(Transform(fval, T("7", MID, HI).move_to(fbox)), run_time=0.6)
        self.caption("this.x = x copies 7 into the field.", wait=1.5)
        self.ending("In your method, which x does each name refer to?")
