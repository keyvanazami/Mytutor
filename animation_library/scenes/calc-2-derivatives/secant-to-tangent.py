import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "secant-to-tangent",
    "title": "From secant line to tangent line",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 2: Differentiation, definition and basic rules",
    "ced_topics": ["2.1", "2.2"],
    "concept": "the derivative as the limit of secant slopes, the slope of the tangent line",
    "description": "On y = x²/2, a secant line through x = 1 and x = 1 + h slides as h shrinks; its slope (f(1+h) − f(1))/h settles on the tangent slope 1.",
    "tags": ["derivative", "definition of derivative", "limit definition", "secant", "tangent line",
             "instantaneous rate of change", "difference quotient", "slope"],
    "aliases": ["derivative at a point", "limit of the difference quotient", "average to instantaneous rate"],
    "example": "y = x²/2 at x = 1",
}


class SecantToTangent(BoardScene):
    def construct(self):
        self.title("Secant slope → tangent slope")
        ax, nums = board_axes((-1, 4, 1), (-1, 5, 1), x_len=7, y_len=4.6)
        VGroup(ax, nums).shift(LEFT * 2.2 + DOWN * 0.3)
        f = lambda x: x * x / 2
        curve = ax.plot(f, x_range=[-0.8, 3.1], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(curve), run_time=1.5)

        h = ValueTracker(2.0)
        p = Dot(ax.c2p(1, f(1)), color=HI)
        q = always_redraw(lambda: Dot(ax.c2p(1 + h.get_value(), f(1 + h.get_value())), color=C3))

        def secant():
            x2 = 1 + h.get_value()
            m = (f(x2) - f(1)) / (x2 - 1)
            return ax.plot(lambda x: f(1) + m * (x - 1), x_range=[-0.6, 3.6], color=C3, stroke_width=3)

        line = always_redraw(secant)
        self.play(FadeIn(p), FadeIn(q), Create(line))
        self.caption("Pick two points on the curve and join them.")

        def readout():
            hv = h.get_value()
            m = (f(1 + hv) - f(1)) / hv
            g = VGroup(
                T("slope =", MID),
                frac("rise", "run", SMALL),
                T(f"= {m:.2f}", MID, C3),
            ).arrange(RIGHT, buff=0.2)
            hh = T(f"h = {hv:.2f}", MID, C3)
            return VGroup(hh, g).arrange(DOWN, aligned_edge=LEFT, buff=0.4).to_edge(RIGHT, buff=0.5).shift(UP * 0.6)

        info = always_redraw(readout)
        self.play(FadeIn(info))
        self.caption("Slide the second point closer: h gets smaller.", wait=0.5)
        self.play(h.animate.set_value(0.5), run_time=3)
        self.wait(0.5)
        self.play(h.animate.set_value(0.02), run_time=3)
        self.caption("The secant settles on one line: the tangent.", wait=2)
        self.caption("Derivative = the slope that the secant slopes approach.", color=HI, wait=2.5)
        self.ending("What do the secant slopes approach on your curve?")
