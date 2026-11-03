import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "polar-graphs",
    "title": "Graphing in polar coordinates",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 3: Trigonometric and polar functions",
    "ced_topics": ["P 3.13", "P 3.14", "P 3.15"],
    "concept": "polar coordinates (r, θ): turn by θ, go out r; a polar function r = f(θ) is drawn by sweeping the angle; reading r from a rectangular graph of r versus θ",
    "description": "A ray sweeps around while its length follows r = 2 sin(2θ); the tip traces a four-petal rose, and a small r-vs-θ graph alongside shows where r is zero or negative.",
    "tags": ["polar coordinates", "polar graph", "r and theta", "rose curve", "limacon", "cardioid", "polar function", "convert polar to rectangular"],
    "aliases": ["how to draw a polar graph", "rose curve petals", "r = f(θ)"],
    "example": "r = 2 sin 2θ",
}


class PolarGraphs(BoardScene):
    def construct(self):
        self.title("Polar: turn by θ, go out r")
        plane = PolarPlane(radius_max=2.2, size=4.8, azimuth_step=12, radius_step=1,
                           background_line_style={"stroke_color": GREY_B, "stroke_opacity": 0.35}).shift(LEFT * 3.4 + DOWN * 0.3)
        ax = Axes(x_range=[0, TAU, PI / 2], y_range=[-2.2, 2.2, 1], x_length=5, y_length=2.6,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(RIGHT * 3.6 + DOWN * 0.6)
        lab = T("r vs θ", SMALL, GREY_A).next_to(ax, UP, buff=0.1)
        self.play(Create(plane), Create(ax), FadeIn(lab))
        r = lambda t: 2 * np.sin(2 * t)
        rg = ax.plot(r, x_range=[0, TAU], color=C2, stroke_width=3)
        self.play(Create(rg))
        th = ValueTracker(0)
        tip = always_redraw(lambda: Dot(plane.pr2pt(r(th.get_value()), th.get_value()), color=HI))
        ray = always_redraw(lambda: Line(plane.pr2pt(0, 0), plane.pr2pt(r(th.get_value()), th.get_value()), color=C3, stroke_width=3))
        cur = always_redraw(lambda: Dot(ax.c2p(th.get_value(), r(th.get_value())), color=HI))
        trace = TracedPath(tip.get_center, stroke_color=C1, stroke_width=4)
        eq = T("r = 2 sin 2θ", MID, HI).next_to(ax, DOWN, buff=0.6)
        self.play(Write(eq))
        self.add(trace, ray, tip, cur)
        self.caption("Sweep the angle; the ray's length is r.", wait=0.2)
        self.play(th.animate.set_value(PI / 2), run_time=3, rate_func=linear)
        self.caption("r grows then shrinks back to 0: one petal.", wait=0.2)
        self.play(th.animate.set_value(PI), run_time=3, rate_func=linear)
        self.caption("Negative r points the opposite way: the next petal.", wait=0.2)
        self.play(th.animate.set_value(TAU), run_time=4, rate_func=linear)
        self.caption("Read r from the r-vs-θ graph to place each point.", color=HI, wait=2.5)
        self.ending("What is r at the angles in yours?")
