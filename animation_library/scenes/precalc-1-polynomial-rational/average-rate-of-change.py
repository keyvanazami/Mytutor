import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "average-rate-of-change",
    "title": "Average rate of change",
    "courses": ["AP Precalculus", "AP Calculus AB", "AP Calculus BC"],
    "unit": "Precalc 1: Polynomial and rational functions",
    "ced_topics": ["P 1.1", "P 1.3", "P 1.4"],
    "concept": "average rate of change (f(b) − f(a))/(b − a) is the slope of the secant line; changing rates of change show whether a graph is concave up or down",
    "description": "On y = x², secant lines over [0, 1], [1, 2], [2, 3] get steeper (rates 1, 3, 5), so the rate of change is increasing and the graph is concave up.",
    "tags": ["average rate of change", "secant line", "slope", "rate of change", "difference quotient", "increasing rate", "concave up", "change in y over change in x"],
    "aliases": ["rise over run between two points", "f(b) minus f(a) over b minus a"],
    "example": "y = x² over [0,1], [1,2], [2,3]",
}


class AverageRateOfChange(BoardScene):
    def construct(self):
        self.title("Average rate of change = secant slope")
        ax, nums = board_axes((0, 3.5, 1), (0, 10, 2), x_len=6, y_len=4.8, size=20)
        VGroup(ax, nums).shift(LEFT * 3.2 + DOWN * 0.3)
        f = lambda x: x * x
        g = ax.plot(f, x_range=[0, 3.2], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)
        panel = side_panel(T("(f(b) − f(a)) / (b − a)", MID, HI), center_x=3.6)
        self.play(Write(panel))
        cols = [C2, C3, C4]
        rows = VGroup()
        for i, (a, b) in enumerate(((0, 1), (1, 2), (2, 3))):
            sec = Line(ax.c2p(a, f(a)), ax.c2p(b, f(b)), color=cols[i], stroke_width=4)
            run = DashedLine(ax.c2p(a, f(a)), ax.c2p(b, f(a)), color=cols[i], stroke_width=2)
            rise = DashedLine(ax.c2p(b, f(a)), ax.c2p(b, f(b)), color=cols[i], stroke_width=2)
            r = T(f"[{a}, {b}]:  ({f(b)} − {f(a)}) / 1 = {f(b) - f(a)}", MID, cols[i])
            rows.add(r)
            rows.arrange(DOWN, aligned_edge=LEFT, buff=0.3).next_to(panel, DOWN, buff=0.5).align_to(panel, LEFT)
            self.play(Create(sec), Create(run), Create(rise), Write(r), run_time=1.2)
            if i == 0:
                self.caption("Change in y divided by change in x: the secant's slope.", wait=1)
        self.caption("Rates 1, 3, 5: the rate of change is increasing.")
        self.caption("Increasing rates of change → concave up.", color=HI, wait=2.5)
        self.ending("What are f(a) and f(b) on your interval?")
