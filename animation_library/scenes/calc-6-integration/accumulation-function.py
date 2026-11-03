import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "accumulation-function",
    "title": "Accumulation functions",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 6: Integration and accumulation of change",
    "ced_topics": ["6.4", "6.5", "8.3"],
    "concept": "an accumulation function g(x) = ∫ₐˣ f(t) dt measures area so far; it grows where f > 0, shrinks where f < 0, and peaks where f crosses from positive to negative",
    "description": "A shaded area under a rate graph f(t) sweeps to the right while its running total is plotted below as g(x); g rises while f is positive, peaks when f hits zero, then falls.",
    "tags": ["accumulation function", "area so far", "integral as a function", "net change", "rate", "g(x) = integral", "graph of g", "total amount"],
    "aliases": ["g(x) equals the integral from a to x", "amount at time t from a rate", "accumulated change"],
    "example": "f(t) = 2 − t on [0, 4]",
}


class AccumulationFunction(BoardScene):
    def construct(self):
        self.title("Accumulation: area so far")
        f = lambda t: 2 - t
        G = lambda x: 2 * x - x * x / 2
        top = Axes(x_range=[0, 4.3, 1], y_range=[-2.3, 2.3, 1], x_length=7, y_length=2.4,
                   axis_config={"color": GREY_B, "include_tip": False}).shift(UP * 1.2 + LEFT * 0.5)
        bot = Axes(x_range=[0, 4.3, 1], y_range=[-0.5, 2.5, 1], x_length=7, y_length=2.2,
                   axis_config={"color": GREY_B, "include_tip": False}).shift(DOWN * 1.7 + LEFT * 0.5)
        g = top.plot(f, x_range=[0, 4.2], color=C1, stroke_width=4)
        lt = T("rate f(t)", SMALL, C1).next_to(top, RIGHT, buff=0.2)
        lb = T("g(x) = area\nfrom 0 to x", SMALL, C3).next_to(bot, RIGHT, buff=0.2)
        self.play(Create(top), Create(bot), Create(g), Write(lt), Write(lb), run_time=2)
        x = ValueTracker(0.01)
        def area():
            xv = x.get_value()
            parts = VGroup()
            if xv > 0:
                parts.add(top.get_area(g, x_range=[0, min(xv, 2)], color=C2, opacity=0.5))
            if xv > 2:
                parts.add(top.get_area(g, x_range=[2, xv], color=C3, opacity=0.5))
            return parts
        sh = always_redraw(area)
        dot = always_redraw(lambda: Dot(bot.c2p(x.get_value(), G(x.get_value())), color=HI))
        trace = TracedPath(dot.get_center, stroke_color=C3, stroke_width=4)
        self.add(sh, trace, dot)
        self.caption("f > 0: area adds up, so g rises.", wait=0.2)
        self.play(x.animate.set_value(2), run_time=3, rate_func=linear)
        self.caption("f = 0: g stops rising: a maximum.", wait=1.2)
        self.caption("f < 0: area counts negative, so g falls.", wait=0.2)
        self.play(x.animate.set_value(4), run_time=3, rate_func=linear)
        self.caption("g′(x) = f(x): the rate you integrate is g's slope.", color=HI, wait=2.5)
        self.ending("Is your rate positive or negative there?")
