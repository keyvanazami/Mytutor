import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "definite-integral-area",
    "title": "The definite integral as signed area",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 6: Integration and accumulation of change",
    "ced_topics": ["6.1", "6.6"],
    "concept": "the definite integral as net signed area: area above the x-axis counts positive, below counts negative; properties like reversing limits and adding intervals",
    "description": "For y = x − 1 on [0, 3], the triangle below the axis (−1/2) and the one above (+2) are shaded in different colors and combined into a net integral of 3/2.",
    "tags": ["definite integral", "signed area", "net area", "area below the axis", "integral properties", "geometry", "total area vs net area"],
    "aliases": ["integral using geometry", "negative area", "net change vs total area"],
    "example": "∫₀³ (x − 1) dx = 3/2",
}


class DefiniteIntegralArea(BoardScene):
    def construct(self):
        self.title("Definite integral = signed area")
        ax, nums = board_axes((-1, 4, 1), (-2, 3, 1), x_len=6.6, y_len=4.6)
        VGroup(ax, nums).shift(LEFT * 3 + DOWN * 0.3)
        g = ax.plot(lambda x: x - 1, x_range=[-0.8, 3.6], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)
        below = Polygon(ax.c2p(0, 0), ax.c2p(0, -1), ax.c2p(1, 0), color=C3, fill_opacity=0.55, stroke_width=0)
        above = Polygon(ax.c2p(1, 0), ax.c2p(3, 2), ax.c2p(3, 0), color=C2, fill_opacity=0.55, stroke_width=0)
        panel = side_panel(T("∫ from 0 to 3 of (x − 1) dx", MID),
                           T("below: −1/2", MID, C3), T("above: +2", MID, C2),
                           T("net = 2 − 1/2 = 3/2", BIG, HI), T("total area = 5/2", SMALL), center_x=3.9)
        self.play(Write(panel[0]))
        self.play(FadeIn(below), Write(panel[1]))
        self.caption("Area under the axis counts as negative.")
        self.play(FadeIn(above), Write(panel[2]))
        self.caption("Area over the axis counts as positive.")
        self.play(Write(panel[3]))
        self.caption("The integral adds them with signs: net area.", wait=1.5)
        self.play(Write(panel[4]))
        self.caption("Total area would make both positive instead.", color=HI, wait=2.5)
        self.ending("Which parts of your graph are below the axis?")
