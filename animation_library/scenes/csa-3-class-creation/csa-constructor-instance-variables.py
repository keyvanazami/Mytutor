import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-constructor-instance-variables",
    "title": "Constructors set up an object's instance variables",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 3: Class Creation",
    "ced_topics": ["3.3", "3.4"],
    "concept": "new creates an object whose instance variables start at default values, the constructor's parameters receive copies of the arguments, the constructor assigns them to the private instance variables, and the parameters disappear when the constructor ends",
    "description": "For new Account(\"Ana\", 50.0) a highlight walks the code: an Account object appears with owner = null and balance = 0.0, the arguments are copied into parameters n and b, owner = n and balance = b fill the fields, the parameter boxes vanish, and variable a gets an arrow to the finished object.",
    "tags": ["constructor", "instance variables", "new keyword", "parameters vs instance variables", "default values null 0.0", "private fields", "encapsulation", "object creation", "class anatomy"],
    "aliases": ["what does a constructor do", "why do my instance variables stay null", "what happens when I call new"],
    "example": "Account a = new Account(\"Ana\", 50.0) with fields owner and balance",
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


def field_row(label, val, color=CHALK):
    return VGroup(T(label, SMALL, GREY_A), T(val, SMALL, color)).arrange(RIGHT, buff=0.2)


class CsaConstructorInstanceVariables(BoardScene):
    def goto(self, i, run_time=0.5):
        y = self.txt[i].get_center()[1]
        x = self.txt.get_center()[0]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.48, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([x, y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([x, y, 0]), run_time=run_time)

    def construct(self):
        self.title("Constructors and instance variables")
        lines = ["public class Account {", "    private String owner;", "    private double balance;",
                 "    public Account(String n,", "            double b) {", "        owner = n;",
                 "        balance = b;", "    }", "}", "Account a =", '    new Account("Ana", 50.0);']
        panel = jcode(lines, size=26).move_to([-3.05, 0.15, 0])
        self.txt = panel[1]
        self.bar = None
        self.play(FadeIn(panel), run_time=0.7)

        obj = RoundedRectangle(width=3.2, height=2.0, corner_radius=0.15, stroke_color=C3, stroke_width=3,
                               fill_color=C3, fill_opacity=0.12).move_to([5.0, 1.2, 0])
        otit = T("Account object", SMALL, C3).next_to(obj.get_top(), DOWN, buff=0.12)
        own = field_row("owner:", "null").move_to(obj).shift(DOWN * 0.05)
        bal = field_row("balance:", "0.0").next_to(own, DOWN, buff=0.2, aligned_edge=LEFT)
        self.goto(10)
        self.play(FadeIn(VGroup(obj, otit, own, bal), shift=LEFT * 0.3), run_time=0.8)
        self.caption("new makes an object; fields start at defaults.", wait=1.0)

        frame = DashedVMobject(Rectangle(width=3.2, height=1.6, color=GREY_B), num_dashes=40).move_to([5.0, -1.5, 0])
        ftit = T("parameters", SMALL, GREY_A).next_to(frame.get_top(), DOWN, buff=0.1)
        pn = field_row("n:", '"Ana"', C2).move_to(frame).shift(DOWN * 0.05 + LEFT * 0.2)
        pb = field_row("b:", "50.0", C2).next_to(pn, DOWN, buff=0.15, aligned_edge=LEFT)
        self.goto(3)
        self.play(Create(frame), FadeIn(ftit), FadeIn(pn, shift=RIGHT * 0.2), FadeIn(pb, shift=RIGHT * 0.2), run_time=0.9)
        self.caption("The arguments are copied into n and b.", wait=1.0)
        self.goto(5)
        self.play(Transform(own[1], T('"Ana"', SMALL, HI).move_to(own[1], aligned_edge=LEFT)),
                  TransformFromCopy(pn[1], own[1].copy().set_opacity(0)), run_time=0.8)
        self.goto(6)
        self.play(Transform(bal[1], T("50.0", SMALL, HI).move_to(bal[1], aligned_edge=LEFT)), run_time=0.8)
        self.caption("The constructor copies them into the fields.", wait=1.0)
        self.goto(7)
        self.play(FadeOut(VGroup(frame, ftit, pn, pb), shift=DOWN * 0.2), run_time=0.8)
        self.caption("Parameters vanish when the constructor ends.", wait=1.0)
        self.goto(10)
        abox = Rectangle(width=0.9, height=0.75, stroke_color=C1, stroke_width=3).move_to([1.75, 1.2, 0])
        alab = T("a", MID, C1).next_to(abox, UP, buff=0.12)
        adot = Dot(abox.get_center(), color=C1)
        aar = Arrow(adot.get_center(), obj.get_left(), buff=0.05, color=C1, stroke_width=4)
        self.play(FadeIn(abox), FadeIn(alab), FadeIn(adot), GrowArrow(aar), run_time=0.9)
        self.caption("a now refers to the finished object.", wait=1.0)
        self.caption("The fields are private: only Account's code sets them.", wait=1.4)
        self.ending("Does your constructor set every instance variable?")
