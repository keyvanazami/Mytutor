import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "derivative-of-exponential",
    "title": "Why eˣ is its own derivative",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 2: Differentiation, definition and basic rules",
    "ced_topics": ["2.10"],
    "concept": "the derivative of eˣ is eˣ (slope equals height), and of aˣ is aˣ ln a; derivative of ln x is 1/x",
    "description": "Along y = eˣ a tangent's slope and the point's height are shown side by side and stay equal; then the general rules for aˣ and ln x.",
    "tags": ["exponential", "derivative of e^x", "natural exponential", "e", "a^x", "ln", "natural log derivative"],
    "aliases": ["d/dx e^x", "derivative of 2^x", "derivative of ln x"],
    "example": "eˣ at x = −1, 0, 1",
}


class DerivativeOfExponential(BoardScene):
    def construct(self):
        self.title("eˣ: slope = height")
        ax, nums = board_axes((-2, 2, 1), (0, 7, 1), x_len=6, y_len=5)
        VGroup(ax, nums).shift(LEFT * 3 + DOWN * 0.3)
        g = ax.plot(np.exp, x_range=[-2, 1.9], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)
        x = ValueTracker(-1.5)
        tan = always_redraw(lambda: tangent_line(ax, np.exp, x.get_value(), 2.4, C3))
        dot = always_redraw(lambda: Dot(ax.c2p(x.get_value(), np.exp(x.get_value())), color=HI))
        bar = always_redraw(lambda: Line(ax.c2p(x.get_value(), 0), ax.c2p(x.get_value(), np.exp(x.get_value())), color=HI, stroke_width=3))
        read = always_redraw(lambda: side_panel(
            T(f"height = {np.exp(x.get_value()):.2f}", MID, HI),
            T(f"slope  = {deriv(np.exp, x.get_value()):.2f}", MID, C3), center_x=3.8))
        self.add(bar, tan, dot, read)
        self.caption("Compare the height of the point with the slope there.", wait=0.2)
        self.play(x.animate.set_value(1.5), run_time=5, rate_func=linear)
        self.caption("They match everywhere: (eˣ)′ = eˣ.")
        more = side_panel(T("(aˣ)′ = aˣ · ln a", MID, C2), T("(ln x)′ = 1/x", MID, C2), top=0.2, center_x=3.8)
        self.play(Write(more))
        self.caption("Other bases pick up a factor of ln a.", color=HI, wait=2.5)
        self.ending("Is your base e, or another number?")
