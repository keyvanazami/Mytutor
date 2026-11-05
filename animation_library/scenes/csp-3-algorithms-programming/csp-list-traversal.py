import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csp-list-traversal",
    "title": "Traversing a list with FOR EACH (AP pseudocode)",
    "courses": ["AP Computer Science Principles"],
    "unit": "CSP 3: Algorithms and Programming",
    "ced_topics": ["3.8", "3.10"],
    "concept": "FOR EACH item IN aList visits every element of the list in order, assigning each one to the loop variable; lists in AP pseudocode are indexed starting at 1",
    "description": "For nums ← [7, 2, 9, 4] with index labels 1 to 4, a highlight walks the AP pseudocode loop: the item n points at each element in turn while total goes 0, 7, 9, 18, 22, and DISPLAY(total) prints 22; nums[1] is shown to be 7 because indexes start at 1.",
    "tags": ["list traversal", "FOR EACH loop", "AP pseudocode", "lists start at index 1", "sum of a list", "accumulator", "iteration", "exam reference sheet", "LENGTH of list"],
    "aliases": ["how does FOR EACH work", "what is the first index of a list in AP CSP", "how do I add up a list"],
    "example": "nums ← [7, 2, 9, 4]; total ends at 22",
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


class CspListTraversal(BoardScene):
    def goto(self, i, run_time=0.35):
        y = self.txt[i].get_center()[1]
        x = self.txt.get_center()[0]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.52, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([x, y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([x, y, 0]), run_time=run_time)

    def construct(self):
        self.title("FOR EACH list traversal")
        lines = ["nums ← [7, 2, 9, 4]", "total ← 0", "FOR EACH n IN nums", "{", "   total ← total + n", "}",
                 "DISPLAY(total)"]
        panel = jcode(lines, size=30).move_to([-3.6, 0.2, 0])
        self.txt = panel[1]
        self.bar = None
        self.play(FadeIn(panel), run_time=0.6)
        vals = [7, 2, 9, 4]
        cells = VGroup(*[VGroup(Square(1.0, stroke_color=C1, stroke_width=3, fill_color=C1, fill_opacity=0.12),
                                T(str(v), MID)) for v in vals]).arrange(RIGHT, buff=0.1).move_to([3.4, 1.7, 0])
        for c in cells:
            c[1].move_to(c[0])
        idx = VGroup(*[T(str(k + 1), SMALL, HI).next_to(c, UP, buff=0.12) for k, c in enumerate(cells)])
        self.goto(0)
        self.play(FadeIn(cells), FadeIn(idx), run_time=0.6)
        self.caption("Lists in AP pseudocode start at index 1.", wait=0.8)

        def vb(name, y, color):
            b = Rectangle(width=1.3, height=0.8, stroke_color=color, stroke_width=3).move_to([3.9, y, 0])
            return VGroup(b, T(name, MID, color).next_to(b, LEFT, buff=0.2))
        nb, tb = vb("n", -0.2, C2), vb("total", -1.3, HI)
        self.goto(1)
        tv = T("0", MID).move_to(tb[0])
        self.play(FadeIn(tb), FadeIn(tv), FadeIn(nb), run_time=0.5)
        nv = None
        ptr = None
        total = 0
        for k, v in enumerate(vals):
            rt = 0.35 if k < 2 else 0.25
            self.goto(2, rt)
            new_nv = T(str(v), MID, C2).move_to(nb[0])
            new_ptr = SurroundingRectangle(cells[k], color=C2, buff=0.05, stroke_width=6)
            anims = [TransformFromCopy(cells[k][1], new_nv)]
            anims.append(Transform(ptr, new_ptr) if ptr is not None else Create(new_ptr))
            if nv is not None:
                anims.append(FadeOut(nv))
            self.play(*anims, run_time=rt + 0.1)
            if ptr is None:
                ptr = new_ptr
            nv = new_nv
            self.goto(4, rt)
            total += v
            self.play(Transform(tv, T(str(total), MID, HI).move_to(tb[0])), run_time=rt)
            if k == 0:
                self.caption("Each pass, n is the next element of the list.", wait=0.6)
            if k == 1:
                self.caption("total collects the sum as it goes.", wait=0.2)
        self.goto(6)
        out = T("displays 22", MID, HI).next_to(tb, DOWN, buff=0.35).align_to(tb[1], LEFT)
        self.play(FadeIn(out, shift=UP * 0.2), FadeOut(ptr), run_time=0.5)
        self.caption("7 + 2 + 9 + 4 = 22, and nums[1] is 7.", wait=1.5)
        self.ending("What should happen to each element in your list?")
