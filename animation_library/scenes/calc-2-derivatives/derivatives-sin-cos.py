import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "derivatives-sin-cos",
    "title": "Why the derivative of sin is cos",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 2: Differentiation, definition and basic rules",
    "ced_topics": ["2.10"],
    "concept": "derivatives of sine and cosine: the slope of sin x traces cos x, and the slope of cos x traces −sin x",
    "description": "A tangent line slides along y = sin x while its slope is plotted underneath; the traced slope graph lands exactly on y = cos x.",
    "tags": ["derivative of sine", "derivative of cosine", "trig derivatives", "sin", "cos", "slope", "trigonometric functions"],
    "aliases": ["d/dx sin x", "d/dx cos x", "trig function derivatives"],
    "example": "sin x on [0, 2π]",
}


class DerivativesSinCos(BoardScene):
    def construct(self):
        self.title("Slope of sin x is cos x")
        top = Axes(x_range=[0, 6.6, 1], y_range=[-1.3, 1.3, 1], x_length=9, y_length=2.2,
                   axis_config={"color": GREY_B, "include_tip": False}).shift(UP * 1.2)
        bot = top.copy().shift(DOWN * 2.9)
        g = top.plot(np.sin, x_range=[0, 6.4], color=C1, stroke_width=4)
        cosg = bot.plot(np.cos, x_range=[0, 6.4], color=C2, stroke_width=3).set_stroke(opacity=0.35)
        lt = T("sin x", MID, C1).next_to(top, LEFT, buff=0.2)
        lb = T("slope", MID, C3).next_to(bot, LEFT, buff=0.2)
        self.play(Create(top), Create(bot), Create(g), Write(lt), Write(lb), run_time=2)
        x = ValueTracker(0)
        tan = always_redraw(lambda: tangent_line(top, np.sin, x.get_value(), 1.6, C3))
        pd = always_redraw(lambda: Dot(bot.c2p(x.get_value(), np.cos(x.get_value())), color=C3))
        trace = TracedPath(pd.get_center, stroke_color=C3, stroke_width=4)
        self.add(trace, tan, pd)
        self.caption("Plot the slope of sin x at every point…", wait=0.2)
        self.play(x.animate.set_value(6.4), run_time=7, rate_func=linear)
        self.play(cosg.animate.set_stroke(opacity=1))
        lc = T("cos x", MID, C2).next_to(bot, RIGHT, buff=0.1).shift(UP * 0.4)
        self.play(Write(lc))
        self.caption("…the slopes make the cosine curve.")
        rules = T("(sin x)′ = cos x        (cos x)′ = −sin x", MID, HI).to_edge(DOWN, buff=1.1)
        self.play(Write(rules))
        self.caption("Same idea for cos: its slope traces −sin x.", color=HI, wait=2.5)
        self.ending("Which trig function are you differentiating?")
