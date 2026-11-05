import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csp-reasonable-time",
    "title": "Reasonable vs unreasonable time: polynomial vs exponential growth",
    "courses": ["AP Computer Science Principles"],
    "unit": "CSP 3: Algorithms and Programming",
    "ced_topics": ["3.17"],
    "concept": "Algorithms whose number of steps grows polynomially with input size (n, n²) run in reasonable time, while those that grow exponentially (2ⁿ) run in unreasonable time, so heuristics are used to find approximate solutions",
    "description": "Step counts are graphed against input size n from 0 to 10: n and n² stay low while 2ⁿ shoots past 1,000 at n = 10; a table then shows n = 10, 20, 30 giving n² = 100, 400, 900 but 2ⁿ ≈ 1 thousand, 1 million and 1 billion steps, labelled reasonable and unreasonable.",
    "tags": ["algorithmic efficiency", "reasonable time", "unreasonable time", "polynomial vs exponential", "2 to the n", "n squared", "heuristic", "run time growth", "number of steps"],
    "aliases": ["what is reasonable time in AP CSP", "why is exponential time unreasonable", "when do we use a heuristic"],
    "example": "n, n² and 2ⁿ steps for n = 10, 20, 30",
}


class CspReasonableTime(BoardScene):
    def construct(self):
        self.title("Reasonable vs unreasonable time")
        ax, extras = board_axes((0, 10, 2), (0, 1000, 250), x_len=6.0, y_len=4.6, x_label="n", y_label="steps", size=20)
        VGroup(ax, extras).move_to([-3.1, 0.0, 0])
        self.play(Create(ax), FadeIn(extras), run_time=0.8)
        lin = ax.plot(lambda x: x, x_range=[0, 10], color=C1, stroke_width=5)
        sq = ax.plot(lambda x: x * x, x_range=[0, 10], color=C2, stroke_width=5)
        ex = ax.plot(lambda x: 2 ** x, x_range=[0, np.log2(1000)], color=C3, stroke_width=5)
        l1 = T("n  (linear)", SMALL, C1).move_to(ax.c2p(0.6, 900), aligned_edge=LEFT)
        l2 = T("n²  (quadratic)", SMALL, C2).next_to(l1, DOWN, buff=0.2, aligned_edge=LEFT)
        l3 = T("2ⁿ", SMALL, C3).next_to(ax.c2p(np.log2(1000), 1000), LEFT, buff=0.15)
        self.play(Create(lin), FadeIn(l1), run_time=0.8)
        self.play(Create(sq), FadeIn(l2), run_time=0.9)
        self.caption("Polynomial steps (n, n²) grow at a steady pace.", wait=0.6)
        self.play(Create(ex), FadeIn(l3), run_time=1.4)
        self.caption("Exponential steps (2ⁿ) double with every +1 in n.", wait=0.8)

        tbl, cells = grid_table([["n", "n²", "2ⁿ"], ["10", "100", "≈ 1 thousand"], ["20", "400", "≈ 1 million"],
                                 ["30", "900", "≈ 1 billion"]], size=26, row_height=0.62)
        tbl.move_to([3.6, 0.7, 0])
        for r in cells[1:]:
            for c in r:
                c.set_opacity(0)
        self.play(FadeIn(tbl[0]), FadeIn(VGroup(*cells[0])), run_time=0.5)
        for r in range(1, 4):
            self.play(*[cells[r][c].animate.set_opacity(1) for c in range(3)], run_time=0.45)
        self.play(*[cells[r][2].animate.set_color(C3) for r in range(1, 4)],
                  *[cells[r][1].animate.set_color(C2) for r in range(1, 4)], run_time=0.4)
        ok = T("reasonable", SMALL, C2).next_to(tbl, DOWN, buff=0.25).align_to(tbl, LEFT)
        bad = T("unreasonable", SMALL, C3).next_to(tbl, DOWN, buff=0.7).align_to(tbl, RIGHT)
        self.play(FadeIn(ok), FadeIn(bad), run_time=0.5)
        self.caption("At n = 30: 900 steps vs about a billion.", wait=1.0)
        self.caption("Unreasonable? Use a heuristic for a close answer.", wait=1.5)
        self.ending("Does your algorithm's step count grow like n² or 2ⁿ?")
