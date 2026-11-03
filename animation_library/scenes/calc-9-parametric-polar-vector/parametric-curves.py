import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "parametric-curves",
    "title": "Parametric curves and their slopes",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 9: Parametric equations, polar coordinates and vector-valued functions",
    "ced_topics": ["9.1", "9.2", "9.3"],
    "concept": "parametric equations x(t), y(t) trace a curve over time; slope dy/dx = (dy/dt)/(dx/dt) and the second derivative d²y/dx² = (d/dt of dy/dx)/(dx/dt)",
    "description": "A dot traces x = t², y = t³ − 3t as t runs from −2 to 2 while x(t) and y(t) are shown; the tangent slope at a point is built from dy/dt over dx/dt, with horizontal tangents where dy/dt = 0.",
    "tags": ["parametric", "parametric equations", "dy/dx parametric", "x(t)", "y(t)", "parameter", "horizontal tangent", "vertical tangent", "second derivative parametric"],
    "aliases": ["slope of a parametric curve", "dy/dt over dx/dt", "eliminate the parameter"],
    "example": "x = t², y = t³ − 3t",
}


class ParametricCurves(BoardScene):
    def construct(self):
        self.title("Parametric curves")
        ax, nums = board_axes((-1, 5, 1), (-3, 3, 1), x_len=5.4, y_len=5, size=20)
        VGroup(ax, nums).shift(LEFT * 3.5 + DOWN * 0.3)
        X = lambda t: t * t
        Y = lambda t: t ** 3 - 3 * t
        self.play(Create(ax), FadeIn(nums))
        t = ValueTracker(-2)
        dot = always_redraw(lambda: Dot(ax.c2p(X(t.get_value()), Y(t.get_value())), color=HI))
        path = TracedPath(dot.get_center, stroke_color=C1, stroke_width=4)
        read = always_redraw(lambda: side_panel(
            T(f"t = {t.get_value():+.2f}", MID, HI),
            T(f"x = t² = {X(t.get_value()):.2f}", MID),
            T(f"y = t³ − 3t = {Y(t.get_value()):+.2f}", MID), center_x=3.5))
        self.add(path, dot, read)
        self.caption("As time t runs, the point (x(t), y(t)) draws the curve.", wait=0.2)
        self.play(t.animate.set_value(1.2), run_time=4, rate_func=linear)
        self.caption("Slope: how fast y changes compared with x.", wait=0.5)
        slope = side_panel(T("dy/dx = (dy/dt) / (dx/dt)", MID, HI), T("= (3t² − 3) / (2t)", MID, C3),
                           T("at t = 1.2: 1.32 / 2.4 = 0.55", MID, C3), top=-0.6, center_x=3.5)
        tl = Line(ax.c2p(X(1.2) - 1, Y(1.2) - 0.55), ax.c2p(X(1.2) + 1, Y(1.2) + 0.55), color=C3, stroke_width=3)
        self.play(Write(slope[0]), Create(tl))
        self.play(Write(slope[1]))
        self.play(Write(slope[2]))
        self.caption("Horizontal tangent when dy/dt = 0; vertical when dx/dt = 0.")
        self.play(t.animate.set_value(2), run_time=1.5, rate_func=linear)
        self.caption("Divide the two rates of change with respect to t.", color=HI, wait=2.5)
        self.ending("What are dx/dt and dy/dt in yours?")
