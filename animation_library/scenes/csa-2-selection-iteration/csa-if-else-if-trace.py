import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-if-else-if-trace",
    "title": "Tracing an if / else if / else chain",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 2: Selection and Iteration",
    "ced_topics": ["2.3", "2.4"],
    "concept": "In an if / else if / else chain the conditions are tested top to bottom and only the first true branch runs; every later branch is skipped",
    "description": "With score = 85 a highlight steps through a grade chain: score >= 90 is false so it moves on, score >= 80 is true so grade becomes \"B\", and the remaining else if and else branches are greyed out as skipped even though score >= 70 is also true.",
    "tags": ["if else if", "else if chain", "nested if", "multiway selection", "tracing conditionals", "only one branch runs", "order of conditions", "boolean condition", "selection statement"],
    "aliases": ["which branch of the if statement runs", "why did only one else if run", "how to trace an if else chain"],
    "example": "score = 85 with cutoffs 90, 80, 70 gives grade \"B\"",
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


class CsaIfElseIfTrace(BoardScene):
    def goto(self, i, run_time=0.5):
        y = self.txt[i].get_center()[1]
        x = self.txt.get_center()[0]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.52, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([x, y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([x, y, 0]), run_time=run_time)

    def mark(self, i, word, color):
        m = T(word, SMALL, color).next_to(self.panel[0], RIGHT, buff=0.25)
        m.set_y(self.txt[i].get_center()[1])
        self.play(FadeIn(m, shift=LEFT * 0.2), run_time=0.5)
        return m

    def construct(self):
        self.title("Tracing if / else if / else")
        lines = ["int score = 85;", "String grade;", "if (score >= 90)", '    grade = "A";', "else if (score >= 80)",
                 '    grade = "B";', "else if (score >= 70)", '    grade = "C";', "else", '    grade = "F";']
        self.panel = jcode(lines, size=30).move_to([-3.2, 0.1, 0])
        self.txt = self.panel[1]
        self.bar = None
        self.play(FadeIn(self.panel), run_time=0.7)

        def vbox(name, val, y):
            b = Rectangle(width=1.6, height=0.8, stroke_color=C1, stroke_width=3, fill_color=C1, fill_opacity=0.18)
            b.move_to([4.6, y, 0])
            return VGroup(b, T(name, MID, C1).next_to(b, LEFT, buff=0.25), T(val, MID).move_to(b))
        score = vbox("score", "85", 1.4)
        grade = vbox("grade", "?", 0.2)
        self.goto(0)
        self.play(FadeIn(score), run_time=0.4)
        self.goto(1)
        self.play(FadeIn(grade), run_time=0.4)
        self.goto(2)
        self.mark(2, "false", C3)
        self.caption("Conditions are tested from the top down.", wait=1.0)
        self.caption("85 >= 90 is false, so skip to the next test.", wait=0.6)
        self.goto(4)
        self.mark(4, "true", C2)
        self.goto(5)
        self.play(Transform(grade[2], T('"B"', MID, HI).move_to(grade[0])), run_time=0.7)
        self.caption("85 >= 80 is true: grade gets \"B\".", wait=1.2)
        skipped = VGroup(*self.txt[6:10])
        brace = Brace(skipped, RIGHT, color=GREY_B)
        sk = T("skipped", SMALL, GREY_B).next_to(brace, RIGHT, buff=0.15)
        self.play(skipped.animate.set_opacity(0.3), GrowFromCenter(brace), FadeIn(sk), run_time=0.9)
        self.caption("After one branch runs, the rest are skipped.", wait=1.4)
        self.caption("Even 85 >= 70 is never checked: exactly one runs.", wait=1.6)
        self.play(FadeOut(self.bar), run_time=0.4)
        self.ending("Which condition is the first true one in your code?")
