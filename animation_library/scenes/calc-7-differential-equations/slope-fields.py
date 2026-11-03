import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "slope-fields",
    "title": "Slope fields",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 7: Differential equations",
    "ced_topics": ["7.3", "7.4"],
    "concept": "slope fields: a differential equation dy/dx = f(x, y) gives a slope at every point; short segments show those slopes and solution curves follow them",
    "description": "For dy/dx = x − y, small slope segments are drawn at grid points (computing a few by hand), then solution curves through different starting points flow along the field.",
    "tags": ["slope field", "direction field", "differential equation", "dy/dx", "solution curve", "initial condition", "sketch a solution"],
    "aliases": ["draw the slope field", "match a slope field to a differential equation", "solution through a point"],
    "example": "dy/dx = x − y",
}


class SlopeFields(BoardScene):
    def construct(self):
        self.title("Slope fields")
        ax = Axes(x_range=[-3, 3, 1], y_range=[-3, 3, 1], x_length=5.6, y_length=5.6,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(LEFT * 3.2 + DOWN * 0.3)
        self.play(Create(ax))
        F = lambda x, y: x - y
        eq = side_panel(T("dy/dx = x − y", BIG, HI), T("at (1, 0): slope 1", MID), T("at (0, 1): slope −1", MID),
                        T("at (1, 1): slope 0", MID), center_x=3.6)
        self.play(Write(eq[0]))
        def seg(x, y, color=C1):
            m = F(x, y)
            d = np.array([1, m, 0]); d = d / np.linalg.norm(d)
            p = np.array(ax.c2p(x, y))
            q = np.array(ax.c2p(x + d[0] * 0.3, y + d[1] * 0.3)) - p
            return Line(p - q, p + q, color=color, stroke_width=3)
        for i, (x, y) in enumerate([(1, 0), (0, 1), (1, 1)]):
            self.play(Write(eq[i + 1]), Create(seg(x, y, HI)), run_time=0.8)
        self.caption("Plug each point into dy/dx and draw a tiny line with that slope.")
        field = VGroup(*[seg(x, y) for x in range(-3, 4) for y in range(-3, 4)])
        self.play(LaggedStart(*[Create(s) for s in field], lag_ratio=0.02), run_time=2.5)
        self.caption("Do it everywhere: the slope field.", wait=1)
        curves = VGroup()
        for c, col in ((1.0, C2), (-1.0, C3), (0.0, HI)):
            sol = lambda x, c=c: x - 1 + c * np.exp(-x)
            xs = [x for x in np.linspace(-3, 3, 601) if abs(sol(x)) <= 2.9]
            curves.add(ax.plot(sol, x_range=[xs[0], xs[-1]], color=col, stroke_width=4))
        for cv in curves:
            self.play(Create(cv), run_time=1.5)
        self.caption("Solution curves follow the little lines, like water in a current.", color=HI, wait=2.5)
        self.ending("What slope does your equation give at your point?")
