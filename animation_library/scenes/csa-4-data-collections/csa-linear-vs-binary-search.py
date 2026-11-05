import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-linear-vs-binary-search",
    "title": "Linear search vs binary search",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 4: Data Collections",
    "ced_topics": ["4.14", "4.17"],
    "concept": "Linear search checks elements one by one; binary search works only on sorted data and compares with the middle element, discarding half of the remaining range each time, so it needs far fewer checks",
    "description": "In the sorted 15-element array 3, 8, 12, 15, 21, 27, 33, 40, 46, 52, 58, 64, 71, 79, 85 a pointer sweeps left to right and finds 71 after 13 checks; then binary search sets low = 0 and high = 14, checks mid = 7 (40), 11 (64), 13 (79) and 12 (71), greying out the discarded half each time and finding 71 in 4 checks.",
    "tags": ["binary search", "linear search", "sequential search", "sorted array", "low high mid", "divide in half", "number of comparisons", "log n", "searching algorithms"],
    "aliases": ["how does binary search work", "why does binary search need sorted data", "how many checks does binary search take"],
    "example": "find 71 in [3, 8, 12, 15, 21, 27, 33, 40, 46, 52, 58, 64, 71, 79, 85]: linear 13 checks, binary 4",
}


class CsaLinearVsBinarySearch(BoardScene):
    def construct(self):
        self.title("Linear search vs binary search")
        vals = [3, 8, 12, 15, 21, 27, 33, 40, 46, 52, 58, 64, 71, 79, 85]
        w = 0.8
        cells = VGroup()
        for k, v in enumerate(vals):
            sq = Square(w, stroke_color=C1, stroke_width=3, fill_color=C1, fill_opacity=0.12)
            cells.add(VGroup(sq, T(str(v), SMALL)))
        cells.arrange(RIGHT, buff=0).move_to([0, 0.9, 0])
        for c in cells:
            c[1].move_to(c[0])
        idx = VGroup(*[T(str(k), 20, GREY_A).next_to(c, DOWN, buff=0.1) for k, c in enumerate(cells)])
        target = T("find 71", MID, HI).move_to([-4.8, 2.3, 0])
        self.play(FadeIn(cells), FadeIn(idx), Write(target), run_time=1.0)

        count = T("linear checks: 0", MID, C3).move_to([2.6, 2.3, 0])
        self.play(FadeIn(count), run_time=0.3)
        ptr = Arrow(cells[0].get_top() + UP * 0.7, cells[0].get_top() + UP * 0.05, buff=0, color=C3, stroke_width=5)
        self.add(ptr)
        for k in range(13):
            self.play(ptr.animate.move_to(cells[k].get_top() + UP * 0.37),
                      Transform(count, T(f"linear checks: {k + 1}", MID, C3).move_to(count)), run_time=0.17)
        self.play(cells[12][0].animate.set_fill(C3, 0.5), run_time=0.3)
        self.caption("Linear search checks one by one: 13 checks.", wait=1.0)
        self.play(FadeOut(ptr), cells[12][0].animate.set_fill(C1, 0.12), run_time=0.3)

        bcount = T("binary checks: 0", MID, C2).move_to([2.6, -1.0, 0])
        lowp = T("low", SMALL, C1)
        highp = T("high", SMALL, C1)
        midp = T("mid", SMALL, HI)
        state = T("", SMALL)

        def place(lo, hi, mid, n):
            lp = lowp.copy().next_to(idx[lo], DOWN, buff=0.15)
            hp = highp.copy().next_to(idx[hi], DOWN, buff=0.15) if hi != lo else highp.copy().next_to(lp, DOWN, buff=0.05)
            mp = Arrow(cells[mid].get_top() + UP * 0.7, cells[mid].get_top() + UP * 0.05, buff=0, color=HI, stroke_width=6)
            st = T(f"low = {lo}   high = {hi}   mid = ({lo} + {hi}) / 2 = {mid}", SMALL).move_to([-1.0, -2.1, 0])
            bc = T(f"binary checks: {n}", MID, C2).move_to(bcount)
            return lp, hp, mp, st, bc

        self.caption("Binary search: sorted data, check the middle.", wait=0.3)
        steps = [(0, 14, 7), (8, 14, 11), (12, 14, 13), (12, 12, 12)]
        cur = None
        for n, (lo, hi, mid) in enumerate(steps, start=1):
            parts = place(lo, hi, mid, n)
            if cur is None:
                self.play(*[FadeIn(p) for p in parts], run_time=0.6)
                cur = VGroup(*parts)
            else:
                self.play(*[Transform(a, b) for a, b in zip(cur, parts)], run_time=0.6)
            self.play(Indicate(cells[mid], color=HI), run_time=0.5)
            v = vals[mid]
            if v < 71:
                self.play(*[cells[j].animate.set_opacity(0.25) for j in range(lo, mid + 1)], run_time=0.4)
                if n == 1:
                    self.caption("40 < 71, so throw away the whole left half.", wait=0.8)
            elif v > 71:
                self.play(*[cells[j].animate.set_opacity(0.25) for j in range(mid, hi + 1)], run_time=0.4)
            else:
                self.play(cells[mid][0].animate.set_fill(C2, 0.6), run_time=0.4)
        self.caption("Each check halves the range: found in 4 checks.", wait=1.4)
        self.caption("A million items: linear up to 1,000,000, binary about 20.", wait=1.6)
        self.ending("Is your data sorted, so binary search can be used?")
