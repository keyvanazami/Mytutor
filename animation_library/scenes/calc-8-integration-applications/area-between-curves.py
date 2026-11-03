import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "area-between-curves",
    "title": "Area between curves",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 8: Applications of integration",
    "ced_topics": ["8.4", "8.5", "8.6"],
    "concept": "area between two curves: integrate (top − bottom) dx between the intersection points, or (right − left) dy when slicing horizontally",
    "description": "Between y = x and y = x² on [0, 1], a thin vertical slice of height (x − x²) sweeps across; the integral ∫₀¹ (x − x²) dx = 1/6 adds the slices. Ends with a note on horizontal slices.",
    "tags": ["area between curves", "top minus bottom", "intersection points", "region", "integral", "vertical slices", "horizontal slices", "dy"],
    "aliases": ["area of the region bounded by", "upper minus lower function", "right minus left"],
    "example": "y = x and y = x², area 1/6",
}


class AreaBetweenCurves(BoardScene):
    def construct(self):
        self.title("Area between curves")
        ax, nums = board_axes((0, 1.25, 0.5), (0, 1.25, 0.5), x_len=5.2, y_len=5.0, size=20)
        VGroup(ax, nums).shift(LEFT * 3.4 + DOWN * 0.4)
        top = ax.plot(lambda x: x, x_range=[0, 1.2], color=C1, stroke_width=4)
        bot = ax.plot(lambda x: x * x, x_range=[0, 1.1], color=C2, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(top), Create(bot), run_time=1.5)
        lt = T("y = x", SMALL, C1).next_to(ax.c2p(1.2, 1.2), LEFT, buff=0.1)
        lb = T("y = x²", SMALL, C2).next_to(ax.c2p(1.1, 1.21), RIGHT, buff=0.1)
        self.play(FadeIn(lt), FadeIn(lb))
        dots = VGroup(Dot(ax.c2p(0, 0), color=HI), Dot(ax.c2p(1, 1), color=HI))
        self.play(FadeIn(dots))
        self.caption("Find where they meet: x = 0 and x = 1.")
        x = ValueTracker(0.15)
        slice_ = always_redraw(lambda: Rectangle(
            width=0.18, height=max(0.01, ax.c2p(0, x.get_value() - x.get_value() ** 2)[1] - ax.c2p(0, 0)[1]),
            color=C3, fill_opacity=0.8, stroke_width=0).move_to(ax.c2p(x.get_value(), (x.get_value() + x.get_value() ** 2) / 2)))
        self.add(slice_)
        self.caption("A thin slice: height = top − bottom = x − x².", wait=0.2)
        self.play(x.animate.set_value(0.85), run_time=3)
        area = ax.get_area(top, x_range=[0, 1], bounded_graph=bot, color=C3, opacity=0.45)
        self.play(FadeIn(area), FadeOut(slice_))
        panel = side_panel(T("∫₀¹ (x − x²) dx", MID), T("= 1/2 − 1/3 = 1/6", MID, HI),
                           T("sideways slices: ∫ (right − left) dy", SMALL, C2), center_x=3.6)
        self.play(Write(panel[0]))
        self.play(Write(panel[1]))
        self.caption("Add up the slices: integrate top minus bottom.")
        self.play(Write(panel[2]))
        self.caption("If slices go sideways, use right − left and dy.", color=HI, wait=2.5)
        self.ending("Which curve is on top in your region?")
