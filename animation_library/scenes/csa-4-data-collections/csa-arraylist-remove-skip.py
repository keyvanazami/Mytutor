import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-arraylist-remove-skip",
    "title": "Removing from an ArrayList while looping forward skips elements",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 4: Data Collections",
    "ced_topics": ["4.9", "4.10"],
    "concept": "list.remove(i) shifts every later element one index to the left, so a forward loop that then does i++ skips the element that slid into index i; looping backward (or not incrementing after a removal) checks every element",
    "description": "A loop meant to remove even numbers from [4, 6, 7, 8] runs with an i pointer: removing 4 slides 6 into index 0, i++ jumps to 7 so 6 is never checked, 8 is removed and the list ends as [6, 7]; the loop is then rewritten to run backward from size() − 1 and the same list correctly ends as [7].",
    "tags": ["ArrayList remove", "remove while looping", "skipped element", "elements shift left", "loop backward", "ArrayList traversal", "list.size() changes", "IndexOutOfBoundsException", "ArrayList algorithms"],
    "aliases": ["why does my loop skip elements when removing", "how to remove items from an ArrayList in a loop", "why is one even number still in my list"],
    "example": "list = [4, 6, 7, 8], remove every even number",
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


class CsaArraylistRemoveSkip(BoardScene):
    def goto(self, i, run_time=0.35):
        y = self.txt[i].get_center()[1]
        x = self.txt.get_center()[0]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.5, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([x, y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([x, y, 0]), run_time=run_time)

    def pos(self, k):
        return np.array([-2.1 + 1.4 * k, 0.1, 0])

    def construct(self):
        self.title("ArrayList: remove inside a loop")
        lines = ["for (int i = 0; i < list.size(); i++)", "    if (list.get(i) % 2 == 0)", "        list.remove(i);"]
        panel = jcode(lines, size=26).move_to([0, 2.05, 0])
        self.txt = panel[1]
        self.bar = None
        self.play(FadeIn(panel), run_time=0.6)

        def make(vals):
            cells = []
            for k, v in enumerate(vals):
                sq = Square(1.1, stroke_color=C1, stroke_width=3, fill_color=C1, fill_opacity=0.15)
                cells.append(VGroup(sq, T(str(v), MID)).move_to(self.pos(k)))
            return cells
        cells = make([4, 6, 7, 8])
        idx = VGroup(*[T(str(k), SMALL, GREY_A).next_to(self.pos(k), DOWN, buff=0.7) for k in range(4)])
        self.play(*[FadeIn(c) for c in cells], FadeIn(idx), run_time=0.7)
        ptr = Arrow(self.pos(0) + DOWN * 2.2, self.pos(0) + DOWN * 1.3, buff=0, color=HI, stroke_width=6)
        plab = T("i = 0", SMALL, HI).next_to(ptr, DOWN, buff=0.1)
        self.play(GrowArrow(ptr), FadeIn(plab), run_time=0.5)

        def move_i(k, rt=0.4):
            self.play(ptr.animate.move_to(self.pos(k) + DOWN * 1.75),
                      Transform(plab, T(f"i = {k}", SMALL, HI).move_to(self.pos(k) + DOWN * 2.35)), run_time=rt)

        def remove(k, rt=0.6):
            gone = cells.pop(k)
            self.play(gone.animate.set_color(C3), run_time=rt * 0.5)
            self.play(FadeOut(gone, shift=UP * 0.6), *[cells[j].animate.move_to(self.pos(j)) for j in range(k, len(cells))],
                      run_time=rt)

        self.goto(0)
        self.goto(1)
        self.goto(2)
        remove(0)
        self.caption("remove(i) slides every later element left.", wait=0.8)
        self.goto(0)
        move_i(1)
        miss = T("skipped!", SMALL, C3).next_to(cells[0], UP, buff=0.15)
        self.play(FadeIn(miss), cells[0][0].animate.set_stroke(C3), run_time=0.5)
        self.caption("Then i++ jumps right past the 6 now at index 0.", wait=1.0)
        self.goto(1)
        self.goto(0)
        move_i(2)
        self.goto(1)
        self.goto(2)
        remove(2)
        self.goto(0)
        move_i(3)
        stop = T("3 < 2 is false: stop", SMALL, GREY_A).next_to(plab, RIGHT, buff=0.4)
        self.play(FadeIn(stop), run_time=0.4)
        self.caption("The list ends as [6, 7]: the 6 was never checked.", wait=1.2)

        self.play(*[FadeOut(c) for c in cells], FadeOut(miss), FadeOut(stop), run_time=0.4)
        newl = Text("for (int i = list.size() - 1; i >= 0; i--)", font="monospace", font_size=26, color=C2)
        newl.move_to(self.txt[0], aligned_edge=LEFT)
        newbg = SurroundingRectangle(VGroup(newl, *self.txt[1:]), buff=0.25, color=GREY_D, stroke_width=2,
                                     fill_color=BLACK, fill_opacity=0.25, corner_radius=0.1)
        self.play(Transform(self.txt[0], newl), Transform(panel[0], newbg), run_time=0.7)
        cells = make([4, 6, 7, 8])
        self.play(*[FadeIn(c) for c in cells], run_time=0.4)
        self.caption("Fix: loop backward, from size() − 1 down to 0.", wait=0.4)
        for k in (3, 2, 1, 0):
            move_i(k, 0.3)
            if cells[k][1].text in ("4", "6", "8"):
                remove(k, 0.4)
            else:
                self.play(Indicate(cells[k], color=C2), run_time=0.3)
        self.caption("Shifts only move checked items: [7] is left.", wait=1.4)
        self.ending("After a remove in your loop, which index is checked next?")
