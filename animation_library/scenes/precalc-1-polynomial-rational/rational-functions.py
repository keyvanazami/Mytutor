import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "rational-functions",
    "title": "Rational functions: asymptotes and holes",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 1: Polynomial and rational functions",
    "ced_topics": ["P 1.7", "P 1.8", "P 1.9", "P 1.10", "P 1.11"],
    "concept": "rational functions: a factor that cancels gives a hole, a zero of the denominator that remains gives a vertical asymptote, and the leading terms give the horizontal asymptote",
    "description": "f(x) = (x − 1)(x + 1) / ((x − 1)(x − 2)) is factored: the cancelled (x − 1) leaves a hole at x = 1, x = 2 is a vertical asymptote, and y = 1 the horizontal asymptote; the graph is drawn to fit.",
    "tags": ["rational function", "vertical asymptote", "horizontal asymptote", "hole", "removable discontinuity", "factor and cancel", "domain", "end behavior"],
    "aliases": ["find the asymptotes", "hole or asymptote", "graph a rational function"],
    "example": "(x² − 1)/(x² − 3x + 2)",
}


class RationalFunctions(BoardScene):
    def construct(self):
        self.title("Holes and asymptotes")
        eq = VGroup(T("f(x) =", MID), frac("(x − 1)(x + 1)", "(x − 1)(x − 2)", MID)).arrange(RIGHT, buff=0.2)
        panel = side_panel(eq, T("cancels: x = 1 → hole", MID, C3), T("left: x = 2 → vertical asymptote", MID, C2),
                           T("leading terms x²/x² → y = 1", MID, C4), center_x=3.7, top=2.5)
        ax, nums = board_axes((-3, 5, 1), (-4, 5, 1), x_len=6, y_len=5, size=18)
        VGroup(ax, nums).shift(LEFT * 3.4 + DOWN * 0.3)
        self.play(Create(ax), FadeIn(nums), Write(panel[0]), run_time=1.5)
        self.caption("Factor the top and the bottom first.")
        f = lambda x: (x + 1) / (x - 2)
        self.play(Write(panel[1]))
        hole = open_dot(ax.c2p(1, f(1)), C3, 0.1)
        self.play(FadeIn(hole))
        self.caption("A factor that cancels leaves just a hole.")
        va = DashedLine(ax.c2p(2, -4), ax.c2p(2, 5), color=C2)
        self.play(Write(panel[2]), Create(va))
        self.caption("A zero left in the denominator: the graph shoots off.")
        ha = DashedLine(ax.c2p(-3, 1), ax.c2p(5, 1), color=C4)
        self.play(Write(panel[3]), Create(ha))
        left = ax.plot(f, x_range=[-3, 1.4], color=C1, stroke_width=4)
        right = ax.plot(f, x_range=[2.75, 5], color=C1, stroke_width=4)
        self.play(Create(left), Create(right), run_time=2)
        self.add(hole)
        self.caption("Cancel → hole. Leftover zero below → asymptote.", color=HI, wait=2.5)
        self.ending("Which factors cancel in yours?")
