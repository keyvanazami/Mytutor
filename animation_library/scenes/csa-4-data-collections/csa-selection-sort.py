import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-selection-sort",
    "title": "Selection sort: find the minimum, swap it to the front",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 4: Data Collections",
    "ced_topics": ["4.15"],
    "concept": "Selection sort repeatedly scans the unsorted part of the array for its smallest element and swaps it into the first unsorted position, so the sorted part grows by one each pass",
    "description": "Bars for [5, 2, 8, 1, 4]: a scan arrow moves through the unsorted part while an orange min marker jumps to each new smaller value; pass 1 finds 1 and swaps it with 5, pass 2 leaves 2 in place, pass 3 finds 4 and swaps it with 8, pass 4 leaves 5; the sorted part turns green until the array is [1, 2, 4, 5, 8].",
    "tags": ["selection sort", "sorting algorithm", "find minimum", "swap", "sorted part unsorted part", "passes of selection sort", "trace a sort", "n squared comparisons", "array after each pass"],
    "aliases": ["how does selection sort work", "what does the array look like after two passes of selection sort", "selection sort vs insertion sort"],
    "example": "[5, 2, 8, 1, 4] sorted to [1, 2, 4, 5, 8] in 4 passes",
}


class CsaSelectionSort(BoardScene):
    def construct(self):
        self.title("Selection sort")
        vals = [5, 2, 8, 1, 4]
        base = -1.3
        xs = [-2.8 + 1.4 * k for k in range(5)]
        bars = []
        for k, v in enumerate(vals):
            r = Rectangle(width=1.0, height=v * 0.45, stroke_color=C1, stroke_width=3, fill_color=C1, fill_opacity=0.45)
            r.move_to([xs[k], base + v * 0.225, 0])
            lab = T(str(v), MID).next_to(r, UP, buff=0.1)
            bars.append(VGroup(r, lab))
        idx = VGroup(*[T(str(k), SMALL, GREY_A).move_to([xs[k], base - 0.35, 0]) for k in range(5)])
        self.play(*[GrowFromEdge(b, DOWN) for b in bars], FadeIn(idx), run_time=1.0)
        scan = Arrow([xs[0], base - 1.35, 0], [xs[0], base - 0.65, 0], buff=0, color=HI, stroke_width=6)
        info = T("", SMALL)

        def color_bar(k, col, op=0.45):
            return bars[k][0].animate.set_fill(col, op).set_stroke(col)

        first = True
        for i in range(4):
            m = i
            self.play(color_bar(m, C3, 0.7), scan.animate.move_to([xs[i], base - 1.0, 0]) if not first else FadeIn(scan),
                      run_time=0.4)
            for j in range(i + 1, 5):
                self.play(scan.animate.move_to([xs[j], base - 1.0, 0]), run_time=0.25 if i else 0.35)
                if vals[j] < vals[m]:
                    self.play(color_bar(m, C1), color_bar(j, C3, 0.7), run_time=0.3)
                    m = j
            if first:
                self.caption("Scan the unsorted part for the smallest value.", wait=0.5)
            if m != i:
                a, b = bars[i], bars[m]
                pa, pb = a.get_center(), b.get_center()
                self.play(a.animate.move_to([pb[0], pa[1], 0]), b.animate.move_to([pa[0], pb[1], 0]),
                          run_time=0.8)
                bars[i], bars[m] = bars[m], bars[i]
                vals[i], vals[m] = vals[m], vals[i]
            self.play(color_bar(i, C2, 0.6), run_time=0.3)
            if first:
                self.caption("Swap it into the first unsorted spot.", wait=0.6)
                first = False
            if i == 1:
                self.caption("2 is already the smallest left: no swap needed.", wait=0.4)
        self.play(color_bar(4, C2, 0.6), FadeOut(scan), run_time=0.4)
        self.caption("The green sorted part grows by one each pass.", wait=1.0)
        self.caption("n − 1 passes; each scans the whole unsorted part.", wait=1.5)
        self.ending("After each pass, which spot of your array is final?")
