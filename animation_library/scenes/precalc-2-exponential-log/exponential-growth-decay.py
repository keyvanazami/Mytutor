import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "exponential-growth-decay",
    "title": "Exponential growth and decay",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 2: Exponential and logarithmic functions",
    "ced_topics": ["P 2.3", "P 2.4", "P 2.5", "P 2.6"],
    "concept": "exponential functions y = a·bˣ: a is the starting value, b the growth factor (b > 1 grows, 0 < b < 1 decays); equal steps in x multiply y by the same factor",
    "description": "y = 100·(1.5)ˣ and y = 100·(0.5)ˣ are drawn from the same starting value; arrows show each step of 1 in x multiplies the height by 1.5 or by 0.5, with a horizontal asymptote at 0.",
    "tags": ["exponential function", "exponential growth", "exponential decay", "growth factor", "decay factor", "half-life", "initial value", "percent increase", "a times b to the x"],
    "aliases": ["growth rate vs growth factor", "half life", "compound growth"],
    "example": "100·1.5ˣ and 100·0.5ˣ",
}


class ExponentialGrowthDecay(BoardScene):
    def construct(self):
        self.title("Exponential: multiply by the same factor")
        ax, nums = board_axes((0, 4, 1), (0, 500, 100), x_len=6.4, y_len=4.8, size=18)
        VGroup(ax, nums).shift(LEFT * 3 + DOWN * 0.3)
        up = ax.plot(lambda x: 100 * 1.5 ** x, x_range=[0, 3.9], color=C3, stroke_width=4)
        dn = ax.plot(lambda x: 100 * 0.5 ** x, x_range=[0, 4], color=C2, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), run_time=1)
        panel = side_panel(T("y = a · bˣ", BIG, HI), T("a = start value", MID), T("b > 1: growth", MID, C3), T("0 < b < 1: decay", MID, C2), center_x=4.1, width=4.6)
        self.play(Write(panel[0]), Write(panel[1]))
        self.play(Create(up), Write(panel[2]), run_time=1.5)
        for k in range(3):
            y0, y1 = 100 * 1.5 ** k, 100 * 1.5 ** (k + 1)
            arr = Arrow(ax.c2p(k + 1, y0), ax.c2p(k + 1, y1), buff=0, color=HI, stroke_width=3, max_tip_length_to_length_ratio=0.2)
            lab = T("×1.5", SMALL, HI).next_to(arr, RIGHT, buff=0.05)
            self.play(GrowArrow(arr), FadeIn(lab), run_time=0.6)
        self.caption("Each step of 1 in x multiplies y by 1.5.")
        self.play(Create(dn), Write(panel[3]), run_time=1.5)
        self.caption("× 0.5 each step: halves every time, never reaching 0.")
        self.caption("Equal steps in x → equal ratios in y.", color=HI, wait=2.5)
        self.ending("What is the factor b in your situation?")
