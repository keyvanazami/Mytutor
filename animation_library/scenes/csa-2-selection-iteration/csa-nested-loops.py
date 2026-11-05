import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-nested-loops",
    "title": "Nested loops: the inner loop finishes for every outer pass",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 2: Selection and Iteration",
    "ced_topics": ["2.11", "2.12"],
    "concept": "In nested loops the inner loop runs all of its iterations for each single iteration of the outer loop, so the inner body runs (outer count) × (inner count) times",
    "description": "An outer for loop over r = 1 to 3 holds an inner for loop over c = 1 to 4 that prints a star: counters for r and c tick while stars appear one by one, c resets to 1 at the start of every row, println moves to the next line, and the total 3 × 4 = 12 stars is counted.",
    "tags": ["nested loops", "nested for loop", "inner loop outer loop", "how many times does it print", "rows and columns", "star pattern", "loop counting", "statement execution count", "nested iteration"],
    "aliases": ["how many times does the inner loop run", "how do nested for loops work", "why does c start over"],
    "example": "for r = 1..3 { for c = 1..4 print \"*\"; println } prints 3 rows of 4 stars, 12 in all",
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


class CsaNestedLoops(BoardScene):
    def goto(self, i, run_time=0.3):
        y = self.txt[i].get_center()[1]
        x = self.txt.get_center()[0]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.5, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([x, y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([x, y, 0]), run_time=run_time)

    def construct(self):
        self.title("Nested loops")
        lines = ["for (int r = 1; r <= 3; r++)", "{", "  for (int c = 1; c <= 4; c++)", '    System.out.print("*");',
                 "  System.out.println();", "}"]
        panel = jcode(lines, size=28).move_to([-3.05, 0.6, 0])
        self.txt = panel[1]
        self.bar = None
        self.play(FadeIn(panel), run_time=0.7)

        def vbox(name, x, color):
            b = Rectangle(width=1.0, height=0.75, stroke_color=color, stroke_width=3, fill_color=color, fill_opacity=0.18)
            b.move_to([x, 2.2, 0])
            return VGroup(b, T(name, MID, color).next_to(b, LEFT, buff=0.2), T("", MID))
        rb, cb = vbox("r", 3.4, C1), vbox("c", 5.6, C2)
        self.play(FadeIn(rb), FadeIn(cb), run_time=0.5)
        out_bg = Rectangle(width=4.4, height=2.6, stroke_color=GREY_B, stroke_width=2).move_to([4.3, 0.0, 0])
        out_lab = T("output", SMALL, GREY_A).next_to(out_bg, DOWN, buff=0.12)
        self.play(Create(out_bg), FadeIn(out_lab), run_time=0.5)

        def setv(boxg, v):
            new = T(str(v), MID, HI).move_to(boxg[0])
            return Transform(boxg[2], new) if boxg[2].text else FadeIn(new)

        stars = VGroup()
        for r in range(1, 4):
            self.goto(0)
            nr = T(str(r), MID, HI).move_to(rb[0])
            self.play(FadeOut(rb[2]), FadeIn(nr), run_time=0.25)
            rb.remove(rb[2])
            rb.add(nr)
            for c in range(1, 5):
                fast = r > 1
                self.goto(2, 0.15 if fast else 0.3)
                nc = T(str(c), MID, HI).move_to(cb[0])
                self.play(FadeOut(cb[2]), FadeIn(nc), run_time=0.15 if fast else 0.25)
                cb.remove(cb[2])
                cb.add(nc)
                self.goto(3, 0.15 if fast else 0.3)
                s = T("*", 48, HI).move_to([2.9 + (c - 1) * 0.9, 0.85 - (r - 1) * 0.8, 0])
                stars.add(s)
                self.play(FadeIn(s, scale=1.5), run_time=0.15 if fast else 0.25)
            self.goto(4, 0.25)
            if r == 1:
                self.caption("For r = 1, the inner loop runs c = 1, 2, 3, 4.", wait=0.8)
                self.caption("Then c starts over at 1 for the next r.", wait=0.4)
        self.play(FadeOut(self.bar), run_time=0.3)
        total = T("3 rows × 4 = 12 stars", MID, HI).move_to([-3.2, -1.9, 0])
        self.play(Write(total), Indicate(stars, color=C3), run_time=1.0)
        self.caption("The inner body runs outer × inner = 12 times.", wait=1.6)
        self.ending("How many times does your inner loop run per outer pass?")
