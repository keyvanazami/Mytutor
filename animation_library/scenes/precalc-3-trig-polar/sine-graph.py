import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "sine-graph",
    "title": "Unwrapping the unit circle into the sine graph",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 3: Trigonometric and polar functions",
    "ced_topics": ["P 3.4", "P 3.5"],
    "concept": "the graph of y = sin θ records the height of the point on the unit circle as the angle grows; period 2π, amplitude 1; cosine is the same wave shifted",
    "description": "A point goes round the unit circle on the left while its height is carried across to a graph on the right, tracing one full sine wave from 0 to 2π.",
    "tags": ["sine graph", "sine function", "periodic", "period", "unit circle", "wave", "graph of sin", "cosine graph"],
    "aliases": ["where does the sine wave come from", "graph y = sin x", "sine curve from the circle"],
    "example": "y = sin θ, 0 to 2π",
}


class SineGraph(BoardScene):
    def construct(self):
        self.title("The sine wave is the circle's height")
        c = LEFT * 4.6 + DOWN * 0.3
        R = 1.4
        circ = Circle(radius=R, color=GREY_B).move_to(c)
        ax = Axes(x_range=[0, TAU + 0.3, PI / 2], y_range=[-1.3, 1.3, 1], x_length=7.4, y_length=R * 2.6,
                  axis_config={"color": GREY_B, "include_tip": False}).move_to(RIGHT * 2.3 + DOWN * 0.3)
        ax.shift(UP * (c[1] - ax.c2p(0, 0)[1]))
        ticks = VGroup(*[T(s, SMALL, GREY_A).next_to(ax.c2p(v, 0), DOWN, buff=0.12) for v, s in ((PI / 2, "π/2"), (PI, "π"), (3 * PI / 2, "3π/2"), (TAU, "2π"))])
        self.play(Create(circ), Create(ax), FadeIn(ticks))
        th = ValueTracker(0)
        P = lambda: c + R * np.array([np.cos(th.get_value()), np.sin(th.get_value()), 0])
        dot = always_redraw(lambda: Dot(P(), color=HI))
        rad = always_redraw(lambda: Line(c, P(), color=CHALK, stroke_width=2))
        g = always_redraw(lambda: Dot(ax.c2p(th.get_value(), np.sin(th.get_value())), color=C3))
        link = always_redraw(lambda: DashedLine(P(), ax.c2p(th.get_value(), np.sin(th.get_value())), color=C3, stroke_width=1.5))
        trace = TracedPath(g.get_center, stroke_color=C3, stroke_width=4)
        self.add(trace, rad, dot, link, g)
        self.caption("As the angle grows, plot the point's height.", wait=0.2)
        self.play(th.animate.set_value(PI), run_time=4, rate_func=linear)
        self.caption("Below the axis for angles past π.", wait=0.2)
        self.play(th.animate.set_value(TAU), run_time=4, rate_func=linear)
        self.caption("One full turn = one full wave: period 2π, amplitude 1.", color=HI, wait=2.5)
        self.ending("Where on the circle is your angle?")
