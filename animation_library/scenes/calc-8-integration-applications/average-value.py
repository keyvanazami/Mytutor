import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "average-value",
    "title": "Average value of a function",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 8: Applications of integration",
    "ced_topics": ["8.1"],
    "concept": "the average value of f on [a, b] is (1/(b − a)) ∫ₐᵇ f(x) dx: the height of the rectangle with the same area as under the curve",
    "description": "The area under f(x) = 4 − (x − 2)² on [0, 4] is reshaped into a rectangle of the same area over [0, 4]; its height 8/3 is the average value, matching the integral divided by the width.",
    "tags": ["average value", "mean value of a function", "integral", "area", "rectangle", "mean value theorem for integrals"],
    "aliases": ["average value formula", "1 over b minus a times the integral", "average temperature over time"],
    "example": "f(x) = 4 − (x − 2)² on [0, 4], average 8/3",
}


class AverageValue(BoardScene):
    def construct(self):
        self.title("Average value = level the area out")
        ax, nums = board_axes((0, 4.5, 1), (0, 4.5, 1), x_len=6, y_len=4.6)
        VGroup(ax, nums).shift(LEFT * 3.2 + DOWN * 0.3)
        f = lambda x: 4 - (x - 2) ** 2
        g = ax.plot(f, x_range=[0, 4], color=C1, stroke_width=4)
        area = ax.get_area(g, x_range=[0, 4], color=C2, opacity=0.55)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)
        self.play(FadeIn(area))
        panel = side_panel(T("area = ∫₀⁴ f(x) dx = 32/3", MID, C2), T("width = 4", MID),
                           T("average = (32/3) / 4 = 8/3", MID, HI), T("f_avg = 1/(b − a) · ∫ₐᵇ f(x) dx", MID, HI), center_x=3.7)
        self.play(Write(panel[0]))
        self.caption("Imagine the area is water, and let it settle flat.")
        rect = Rectangle(width=ax.c2p(4, 0)[0] - ax.c2p(0, 0)[0], height=ax.c2p(0, 8 / 3)[1] - ax.c2p(0, 0)[1],
                         color=C2, fill_opacity=0.55, stroke_width=0).move_to(ax.c2p(2, 4 / 3))
        self.play(Transform(area, rect), run_time=2)
        lvl = DashedLine(ax.c2p(0, 8 / 3), ax.c2p(4.3, 8 / 3), color=HI)
        self.play(Create(lvl), Write(panel[1]))
        self.play(Write(panel[2]))
        self.caption("Same area, flat top: that height is the average value.")
        self.play(Write(panel[3]))
        self.caption("Integral divided by the width of the interval.", color=HI, wait=2.5)
        self.ending("What are the integral and the width in yours?")
