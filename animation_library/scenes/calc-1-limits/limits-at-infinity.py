import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "limits-at-infinity",
    "title": "Limits at infinity and horizontal asymptotes",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 1: Limits and continuity",
    "ced_topics": ["1.15"],
    "concept": "the limit as x goes to infinity, horizontal asymptotes, and comparing the leading terms of a rational function",
    "description": "y = (2x + 1)/(x + 1) is traced far to the right; a table shows the +1s stop mattering and the value approaches 2x/x = 2, the horizontal asymptote.",
    "tags": ["limit at infinity", "horizontal asymptote", "end behavior", "rational function", "leading terms", "dominant term"],
    "aliases": ["limit as x goes to infinity", "degree of numerator and denominator", "x approaches infinity"],
    "example": "(2x + 1)/(x + 1) → 2",
}


class LimitsAtInfinity(BoardScene):
    def construct(self):
        self.title("Limits at infinity")
        ax, nums = board_axes((0, 12, 2), (0, 3, 1), x_len=6.8, y_len=3.6)
        VGroup(ax, nums).shift(LEFT * 2.8 + UP * 0.1)
        f = lambda x: (2 * x + 1) / (x + 1)
        curve = ax.plot(f, x_range=[0, 12], color=C1, stroke_width=4)
        asym = DashedLine(ax.c2p(0, 2), ax.c2p(12, 2), color=C3)
        lab = side_panel(T("y = (2x + 1) / (x + 1)", MID, C1))
        self.play(Create(ax), FadeIn(nums), run_time=1)
        self.play(Create(curve), Write(lab), run_time=1.5)
        self.caption("What happens as x gets huge?", wait=1)
        rows = VGroup()
        for x in (10, 100, 1000, 1000000):
            rows.add(T(f"x = {x:,}   →   {f(x):.6f}", SMALL))
        rows = side_panel(*rows, top=1.4, buff=0.25)
        for r in rows:
            self.play(FadeIn(r, shift=RIGHT * 0.2), run_time=0.6)
        self.play(Create(asym))
        self.caption("For huge x, the +1s hardly matter: (2x)/(x) = 2.")
        self.play(FadeOut(rows))
        key = side_panel(T("(2x + 1)/(x + 1) → 2\nas x → ∞", BIG, HI), top=1.2)
        self.play(Write(key))
        self.caption("Compare the leading terms: that is the horizontal asymptote.", color=HI, wait=2.5)
        self.ending("Which terms lead in your fraction?")
