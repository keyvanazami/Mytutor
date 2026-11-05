import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-while-loop-trace",
    "title": "Tracing a while loop with a trace table",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 2: Selection and Iteration",
    "ced_topics": ["2.7"],
    "concept": "A while loop tests its condition before every pass and stops the first time it is false; a trace table records each variable's value pass by pass",
    "description": "A loop adds i to sum while i <= 4: the highlight walks the condition, sum += i and i++ on the first pass, then faster on the later passes while a trace table fills rows (1, true, 1), (2, true, 3), (3, true, 6), (4, true, 10) and finally i = 5, false, so the loop exits and prints 10.",
    "tags": ["while loop", "trace table", "loop condition", "tracing loops", "loop runs how many times", "accumulator sum", "off by one", "loop control variable", "iteration java"],
    "aliases": ["how many times does this while loop run", "how to trace a loop", "what does this loop print"],
    "example": "sum = 0, i = 1; while (i <= 4) { sum += i; i++; } prints 10",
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


class CsaWhileLoopTrace(BoardScene):
    def goto(self, i, run_time=0.4):
        y = self.txt[i].get_center()[1]
        x = self.txt.get_center()[0]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.52, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([x, y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([x, y, 0]), run_time=run_time)

    def construct(self):
        self.title("Tracing a while loop")
        lines = ["int sum = 0;", "int i = 1;", "while (i <= 4)", "{", "    sum += i;", "    i++;", "}",
                 "System.out.println(sum);"]
        panel = jcode(lines, size=30).move_to([-3.75, 0.1, 0])
        self.txt = panel[1]
        self.bar = None
        self.play(FadeIn(panel), run_time=0.7)

        rows = [["i", "i <= 4", "sum"], ["1", "true", "1"], ["2", "true", "3"], ["3", "true", "6"],
                ["4", "true", "10"], ["5", "false", "10"]]
        table, cells = grid_table(rows, size=30, col_width=1.4, row_height=0.6)
        table.move_to([3.4, 0.0, 0])
        for r in cells[1:]:
            for c in r:
                c.set_opacity(0)
        self.play(Create(table[0]), FadeIn(VGroup(*cells[0])), run_time=0.8)
        self.goto(0)
        self.goto(1)

        def fill(r, fast=False):
            rt = 0.25 if fast else 0.45
            self.goto(2, rt)
            self.play(cells[r][0].animate.set_opacity(1), cells[r][1].animate.set_opacity(1).set_color(C2 if r < 5 else C3),
                      run_time=rt)
            if r == 5:
                return
            self.goto(4, rt)
            self.play(cells[r][2].animate.set_opacity(1).set_color(HI), run_time=rt)
            self.goto(5, rt)

        fill(1)
        self.caption("Test i <= 4, then add i to sum, then add 1 to i.", wait=1.0)
        fill(2)
        self.caption("Each pass becomes one row of the trace table.", wait=0.6)
        fill(3, True)
        fill(4, True)
        fill(5)
        self.caption("i = 5 makes i <= 4 false, so the loop stops.", wait=1.2)
        self.goto(7)
        out = T("prints 10", MID, HI).next_to(table, DOWN, buff=0.3)
        self.play(FadeIn(out, shift=UP * 0.2), Indicate(cells[5][2], color=HI), run_time=0.8)
        self.caption("4 passes, 5 tests of the condition, output 10.", wait=1.6)
        self.ending("Make a trace table: when does your condition turn false?")
