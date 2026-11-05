import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-2d-array-row-major",
    "title": "Row-major traversal of a 2D array with nested loops",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 4: Data Collections",
    "ced_topics": ["4.11", "4.12"],
    "concept": "A 2D array is an array of rows: m.length is the number of rows, m[r].length the number of columns, and nested loops with the row loop outside visit the elements in row-major order",
    "description": "The 2 × 3 array {{1, 2, 3}, {4, 5, 6}} is drawn as a grid with row and column indexes; a highlight walks m[0][0], m[0][1], m[0][2] then drops to row 1 while the code highlight alternates between the inner loop and sum += m[r][c], the r, c and sum boxes update to a final sum of 21, and arrows show the row-major path.",
    "tags": ["2D array", "row-major order", "nested loop traversal", "m.length rows", "m[0].length columns", "m[r][c]", "column-major", "sum of 2D array", "two dimensional array java"],
    "aliases": ["how to loop through a 2D array", "what is m.length for a 2D array", "row major vs column major"],
    "example": "int[][] m = {{1, 2, 3}, {4, 5, 6}}; sum of all elements is 21",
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


class Csa2dArrayRowMajor(BoardScene):
    def goto(self, i, run_time=0.3):
        y = self.txt[i].get_center()[1]
        x = self.txt.get_center()[0]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.45, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([x, y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([x, y, 0]), run_time=run_time)

    def construct(self):
        self.title("Row-major traversal of a 2D array")
        lines = ["int[][] m = {{1, 2, 3}, {4, 5, 6}};", "int sum = 0;", "for (int r = 0; r < m.length; r++)",
                 "  for (int c = 0; c < m[r].length; c++)", "    sum += m[r][c];"]
        panel = jcode(lines, size=24).move_to([2.6, 1.6, 0])
        self.txt = panel[1]
        self.bar = None
        self.play(FadeIn(panel), run_time=0.6)

        vals = [[1, 2, 3], [4, 5, 6]]
        cell = 1.05
        origin = np.array([-5.0, 1.1, 0])
        grid = VGroup()
        nums = {}
        for r in range(2):
            for c in range(3):
                sq = Square(cell, stroke_color=C1, stroke_width=3, fill_color=C1, fill_opacity=0.12)
                sq.move_to(origin + RIGHT * c * cell + DOWN * r * cell)
                grid.add(sq)
                nums[(r, c)] = T(str(vals[r][c]), MID).move_to(sq)
        rlabs = VGroup(*[T(f"row {r}", SMALL, C2).next_to(grid[3 * r], LEFT, buff=0.2) for r in range(2)])
        clabs = VGroup(*[T(f"{c}", SMALL, C3).next_to(grid[c], UP, buff=0.15) for c in range(3)])
        ctitle = T("col", SMALL, C3).next_to(clabs, LEFT, buff=0.3)
        self.play(Create(grid), FadeIn(VGroup(*nums.values())), FadeIn(rlabs), FadeIn(clabs), FadeIn(ctitle), run_time=1.0)
        notes = VGroup(T("m.length = 2 rows", SMALL, C2), T("m[r].length = 3 columns", SMALL, C3)).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        notes.move_to([2.6, -0.7, 0])
        self.play(FadeIn(notes), run_time=0.6)
        self.caption("m.length counts rows; m[r].length counts columns.", wait=1.0)

        def vb(name, x, color):
            b = Rectangle(width=1.0, height=0.7, stroke_color=color, stroke_width=3).move_to([x, -1.8, 0])
            return VGroup(b, T(name, MID, color).next_to(b, LEFT, buff=0.15), T("0", MID).move_to(b))
        rb, cb, sb = vb("r", -5.4, C2), vb("c", -3.2, C3), vb("sum", -0.6, HI)
        self.goto(0)
        self.goto(1)
        self.play(FadeIn(rb), FadeIn(cb), FadeIn(sb), run_time=0.5)
        hl = None
        total = 0
        order = []
        for r in range(2):
            self.goto(2, 0.25)
            self.play(Transform(rb[2], T(str(r), MID, HI).move_to(rb[0])), run_time=0.25)
            for c in range(3):
                fast = r == 1
                rt = 0.2 if fast else 0.3
                self.goto(3, rt)
                sq = grid[3 * r + c]
                new_hl = SurroundingRectangle(sq, color=HI, buff=0.0, stroke_width=7)
                self.play(Transform(cb[2], T(str(c), MID, HI).move_to(cb[0])),
                          (Transform(hl, new_hl) if hl is not None else Create(new_hl)), run_time=rt)
                if hl is None:
                    hl = new_hl
                self.goto(4, rt)
                total += vals[r][c]
                self.play(Transform(sb[2], T(str(total), MID, HI).move_to(sb[0])), Indicate(nums[(r, c)], color=HI),
                          run_time=rt + 0.1)
                order.append(sq.get_center())
                if r == 0 and c == 2:
                    self.caption("Row-major: c runs across row 0 first.", wait=0.6)
            if r == 0:
                self.caption("Then r moves down and c starts over at 0.", wait=0.3)
        self.play(FadeOut(hl), FadeOut(self.bar), run_time=0.3)
        path = VGroup(*[Arrow(order[k], order[k + 1], buff=0.3, color=C3, stroke_width=4,
                              max_tip_length_to_length_ratio=0.25) for k in range(5)])
        self.play(LaggedStart(*[GrowArrow(a) for a in path], lag_ratio=0.3), run_time=1.2)
        self.caption("Each element visited once, row by row: sum = 21.", wait=1.5)
        self.ending("Which loop is outside in your code: rows or columns?")
