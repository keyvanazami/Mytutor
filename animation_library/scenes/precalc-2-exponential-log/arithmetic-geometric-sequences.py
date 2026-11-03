import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "arithmetic-geometric-sequences",
    "title": "Arithmetic vs geometric sequences",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 2: Exponential and logarithmic functions",
    "ced_topics": ["P 2.1", "P 2.2", "P 2.3"],
    "concept": "arithmetic sequences add the same difference each step (linear growth); geometric sequences multiply by the same ratio (exponential growth)",
    "description": "Two rows of bars grow side by side: 2, 5, 8, 11 (add 3) and 2, 4, 8, 16 (times 2); the formulas aₙ = a₀ + dn and gₙ = g₀ · rⁿ are shown and the geometric one soon overtakes.",
    "tags": ["arithmetic sequence", "geometric sequence", "common difference", "common ratio", "linear growth", "exponential growth", "explicit formula", "nth term"],
    "aliases": ["add vs multiply", "is it arithmetic or geometric", "formula for the nth term"],
    "example": "2, 5, 8, 11 and 2, 4, 8, 16",
}


class ArithmeticGeometricSequences(BoardScene):
    def construct(self):
        self.title("Add each time vs multiply each time")
        ax = Axes(x_range=[0, 6, 1], y_range=[0, 34, 8], x_length=7, y_length=4.4,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(LEFT * 2.6 + DOWN * 0.4)
        self.play(Create(ax))
        panel = side_panel(T("arithmetic: + 3", MID, C2), T("aₙ = 2 + 3n", MID, C2), T("geometric: × 2", MID, C3),
                           T("gₙ = 2 · 2ⁿ", MID, C3), center_x=4.3, width=4.4)
        self.play(Write(panel[0]), Write(panel[2]))
        for n in range(5):
            a, g = 2 + 3 * n, 2 * 2 ** n
            ba = Rectangle(width=0.32, height=ax.c2p(0, a)[1] - ax.c2p(0, 0)[1], color=C2, fill_opacity=0.7, stroke_width=0).move_to(ax.c2p(n + 0.8, a / 2))
            bg = Rectangle(width=0.32, height=ax.c2p(0, g)[1] - ax.c2p(0, 0)[1], color=C3, fill_opacity=0.7, stroke_width=0).move_to(ax.c2p(n + 1.2, g / 2))
            la = T(str(a), SMALL, C2).next_to(ba, UP, buff=0.05)
            lg = T(str(g), SMALL, C3).next_to(bg, UP, buff=0.05)
            self.play(GrowFromEdge(ba, DOWN), GrowFromEdge(bg, DOWN), FadeIn(la), FadeIn(lg), run_time=0.9)
            if n == 1:
                self.caption("Same step added (+3) vs same factor (×2).", wait=0.3)
        self.play(Write(panel[1]), Write(panel[3]))
        self.caption("Adding makes a line; multiplying makes an exponential.")
        self.caption("Check differences (arithmetic) or ratios (geometric).", color=HI, wait=2.5)
        self.ending("Are the differences or the ratios constant in yours?")
