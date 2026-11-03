import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mean-value-theorem",
    "title": "The mean value theorem",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 5: Analytical applications of differentiation",
    "ced_topics": ["5.1"],
    "concept": "the mean value theorem: on a continuous, differentiable interval some point has instantaneous slope equal to the average slope (f(b) − f(a))/(b − a)",
    "description": "The secant from a to b is drawn; a parallel tangent line slides along the curve until it touches at c, where f′(c) equals the average rate of change.",
    "tags": ["mean value theorem", "MVT", "average rate of change", "instantaneous rate of change", "secant", "tangent", "parallel", "Rolle's theorem"],
    "aliases": ["there exists c such that", "average slope equals instantaneous slope", "Rolle"],
    "example": "f(x) = x³/6 − x + 2 on [0, 3]",
}


class MeanValueTheorem(BoardScene):
    def construct(self):
        self.title("Mean value theorem")
        ax, nums = board_axes((0, 3.5, 1), (0, 4, 1), x_len=6.8, y_len=4.8)
        VGroup(ax, nums).shift(LEFT * 2.8 + DOWN * 0.3)
        f = lambda x: x ** 3 / 6 - x + 2
        g = ax.plot(f, x_range=[0, 3.2], color=C1, stroke_width=4)
        A, B = Dot(ax.c2p(0, f(0)), color=C1), Dot(ax.c2p(3, f(3)), color=C1)
        self.play(Create(ax), FadeIn(nums), Create(g), FadeIn(A), FadeIn(B), run_time=1.5)
        m = (f(3) - f(0)) / 3
        sec = Line(ax.c2p(0, f(0)), ax.c2p(3, f(3)), color=C2, stroke_width=3)
        info = side_panel(T(f"average slope = {m:.1f}", MID, C2),
                          T("somewhere, f′(c) = average slope", MID, HI),
                          T("needs: continuous on [a, b]\ndifferentiable on (a, b)", SMALL), center_x=3.8)
        self.play(Create(sec), Write(info[0]))
        self.caption("The secant gives the average slope over [0, 3].")
        c = np.sqrt(2 * (m + 1))
        x = ValueTracker(0.7)
        par = always_redraw(lambda: Line(
            ax.c2p(x.get_value() - 0.9, f(x.get_value()) - 0.9 * m),
            ax.c2p(x.get_value() + 0.9, f(x.get_value()) + 0.9 * m), color=C3, stroke_width=3))
        dot = always_redraw(lambda: Dot(ax.c2p(x.get_value(), f(x.get_value())), color=HI))
        self.add(par, dot)
        self.caption("Slide a parallel line along the curve…", wait=0.2)
        self.play(x.animate.set_value(c), run_time=3)
        cl = T("c", MID, HI).next_to(ax.c2p(c, 0), DOWN, buff=0.4)
        self.play(Write(cl), Write(info[1]))
        self.caption("…at x = c it just touches: a tangent with the same slope.")
        self.play(Write(info[2]))
        self.caption("Check the conditions before you use it.", color=HI, wait=2.5)
        self.ending("What is the average rate of change on your interval?")
