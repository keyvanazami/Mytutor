import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csp-binary-search",
    "title": "Binary search halves a sorted list",
    "courses": ["AP Computer Science Principles"],
    "unit": "CSP 3: Algorithms and Programming",
    "ced_topics": ["3.11"],
    "concept": "Binary search starts in the middle of a sorted list and eliminates half of the remaining elements with each comparison, so it is often far more efficient than a linear search but requires sorted data",
    "description": "A sorted list of 16 numbers indexed 1 to 16 is searched for 88: the middle element 45 (index 8) is too small so the left half greys out, then 77 (index 12) is too small so another half goes, then 88 (index 14) is found; a counter shows 16 → 8 → 4 elements left, and a table shows that doubling the list adds only one more check.",
    "tags": ["binary search", "sorted list", "eliminate half", "number of comparisons", "efficiency", "linear search vs binary search", "middle element", "log base 2", "search algorithm"],
    "aliases": ["how does binary search work", "why must the list be sorted for binary search", "how many steps does binary search take"],
    "example": "find 88 in a sorted list of 16 numbers: found in 3 checks",
}


class CspBinarySearch(BoardScene):
    def construct(self):
        self.title("Binary search")
        vals = [2, 5, 8, 12, 16, 23, 38, 45, 56, 61, 72, 77, 81, 88, 90, 99]
        cells = VGroup()
        for v in vals:
            sq = Square(0.76, stroke_color=C1, stroke_width=3, fill_color=C1, fill_opacity=0.12)
            cells.add(VGroup(sq, T(str(v), SMALL).move_to(sq)))
        cells.arrange(RIGHT, buff=0).move_to([0, 1.2, 0])
        idx = VGroup(*[T(str(k + 1), 20, GREY_A).next_to(c, DOWN, buff=0.1) for k, c in enumerate(cells)])
        goal = T("find 88", MID, HI).move_to([-4.6, 2.5, 0])
        self.play(FadeIn(cells), FadeIn(idx), Write(goal), run_time=1.0)
        self.caption("The list must be sorted. Start in the middle.", wait=0.6)
        left = T("16 left", MID, C2).move_to([4.4, 2.5, 0])
        self.play(FadeIn(left), run_time=0.3)
        steps = [(1, 16, 8), (9, 16, 12), (13, 16, 14)]
        arrow = None
        for n, (lo, hi, mid) in enumerate(steps, start=1):
            k = mid - 1
            new = Arrow(cells[k].get_bottom() + DOWN * 1.1, cells[k].get_bottom() + DOWN * 0.45, buff=0, color=HI,
                        stroke_width=6)
            if arrow is None:
                arrow = new
                self.play(GrowArrow(arrow), run_time=0.4)
            else:
                self.play(Transform(arrow, new), run_time=0.4)
            v = vals[k]
            cmp_txt = T(f"check {n}: {v} {'<' if v < 88 else '='} 88", MID, CHALK).move_to([0, -1.2, 0])
            if n == 1:
                cur = cmp_txt
                self.play(FadeIn(cur), Indicate(cells[k], color=HI), run_time=0.6)
            else:
                self.play(Transform(cur, cmp_txt), Indicate(cells[k], color=HI), run_time=0.6)
            if v < 88:
                remaining = hi - mid
                self.play(*[cells[j].animate.set_opacity(0.2) for j in range(lo - 1, mid)],
                          Transform(left, T(f"{remaining} left", MID, C2).move_to(left)), run_time=0.6)
                if n == 1:
                    self.caption("45 < 88, so the whole left half is out.", wait=0.6)
            else:
                self.play(cells[k][0].animate.set_fill(C2, 0.6), Transform(left, T("found!", MID, C2).move_to(left)),
                          run_time=0.5)
        self.caption("Each check throws away about half: 3 checks.", wait=0.8)
        tbl, _ = grid_table([["list size", "16", "32", "1,000", "1,000,000"],
                             ["max checks", "5", "6", "10", "20"]], size=24, row_height=0.5)
        tbl.move_to([0, -2.25, 0])
        self.play(FadeIn(tbl), run_time=0.6)
        self.caption("Double the list and you add just one check.", wait=1.6)
        self.ending("Is your list sorted, and what is its middle element?")
