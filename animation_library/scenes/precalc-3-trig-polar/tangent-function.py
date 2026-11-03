import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "tangent-function",
    "title": "The tangent function",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 3: Trigonometric and polar functions",
    "ced_topics": ["P 3.8"],
    "concept": "tan θ = sin θ / cos θ is the slope of the radius on the unit circle; it has vertical asymptotes where cos θ = 0 and period π",
    "description": "As the angle grows the radius gets steeper and its slope tan θ is plotted; near 90° the slope shoots up to infinity (asymptote), then starts again from very negative, repeating every π.",
    "tags": ["tangent", "tan", "tangent graph", "slope", "sin over cos", "asymptote", "period pi", "trigonometric functions"],
    "aliases": ["why does tan have asymptotes", "tan as slope", "graph of tan x"],
    "example": "y = tan θ from −π/2 to 3π/2",
}


class TangentFunction(BoardScene):
    def construct(self):
        self.title("tan θ = slope of the radius")
        c = LEFT * 4.6 + DOWN * 0.3
        R = 1.4
        circ = Circle(radius=R, color=GREY_B).move_to(c)
        ax = Axes(x_range=[-PI / 2, 3 * PI / 2, PI / 2], y_range=[-4, 4, 2], x_length=7, y_length=5,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(RIGHT * 2.3 + DOWN * 0.3)
        ticks = VGroup(*[T(s, SMALL, GREY_A).next_to(ax.c2p(v, 0), DOWN, buff=0.12) for v, s in ((-PI / 2, "−π/2"), (PI / 2, "π/2"), (PI, "π"), (3 * PI / 2, "3π/2"))])
        asym = VGroup(*[DashedLine(ax.c2p(v, -4), ax.c2p(v, 4), color=C3) for v in (-PI / 2, PI / 2, 3 * PI / 2)])
        self.play(Create(circ), Create(ax), FadeIn(ticks))
        th = ValueTracker(-1.2)
        line = always_redraw(lambda: Line(c - 1.8 * np.array([np.cos(th.get_value()), np.sin(th.get_value()), 0]),
                                          c + 1.8 * np.array([np.cos(th.get_value()), np.sin(th.get_value()), 0]), color=HI, stroke_width=3))
        read = always_redraw(lambda: T(f"slope = tan θ = {np.tan(th.get_value()):+.2f}", SMALL, HI).next_to(circ, DOWN, buff=0.4))
        self.add(line, read)
        b1 = ax.plot(np.tan, x_range=[-1.33, 1.33], color=C1, stroke_width=4)
        self.caption("Plot the steepness of the radius as the angle turns.", wait=0.2)
        self.play(th.animate.set_value(1.33), Create(b1), run_time=4, rate_func=linear)
        self.play(Create(asym[1]))
        self.caption("At 90° the radius is vertical: slope undefined, an asymptote.")
        b2 = ax.plot(np.tan, x_range=[PI - 1.33, PI + 1.33], color=C1, stroke_width=4)
        self.play(th.animate.set_value(PI + 1.33), Create(b2), Create(asym[0]), Create(asym[2]), run_time=4, rate_func=linear)
        self.caption("After half a turn the slopes repeat: period π.", color=HI, wait=2.5)
        self.ending("Where is cos θ zero for your function?")
