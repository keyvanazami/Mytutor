import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "derivative-graph",
    "title": "Building the graph of f′ from the graph of f",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 2: Differentiation, definition and basic rules",
    "ced_topics": ["2.2", "2.3", "5.3"],
    "concept": "the derivative as a function: the slope of f at each x becomes the height of f′; f′ is zero at peaks and valleys",
    "description": "A tangent line slides along a wavy cubic on top; underneath, a dot plots the tangent's slope at each x and traces out the graph of f′, crossing zero at the peak and valley.",
    "tags": ["derivative function", "graph of derivative", "f prime", "slope", "tangent line", "increasing", "decreasing", "critical point", "sketching f'"],
    "aliases": ["sketch the derivative from the graph", "match f and f prime", "slope graph"],
    "example": "f(x) = x³/3 − x",
}


class DerivativeGraph(BoardScene):
    def construct(self):
        self.title("Slope of f becomes height of f′")
        f = lambda x: x ** 3 / 3 - x
        top = Axes(x_range=[-2.2, 2.2, 1], y_range=[-1.5, 1.5, 1], x_length=7, y_length=2.4,
                   axis_config={"color": GREY_B, "include_tip": False}).shift(UP * 1.2)
        bot = Axes(x_range=[-2.2, 2.2, 1], y_range=[-1.5, 3.2, 1], x_length=7, y_length=2.6,
                   axis_config={"color": GREY_B, "include_tip": False}).shift(DOWN * 1.7)
        lt = T("f", MID, C1).next_to(top, LEFT)
        lb = T("f′", MID, C3).next_to(bot, LEFT)
        g = top.plot(f, x_range=[-2.1, 2.1], color=C1, stroke_width=4)
        self.play(Create(top), Create(bot), Write(lt), Write(lb), Create(g), run_time=2)
        x = ValueTracker(-2.0)
        tan = always_redraw(lambda: tangent_line(top, f, x.get_value(), 1.8, C3))
        dot = always_redraw(lambda: Dot(top.c2p(x.get_value(), f(x.get_value())), color=HI))
        pd = always_redraw(lambda: Dot(bot.c2p(x.get_value(), deriv(f, x.get_value())), color=C3))
        trace = TracedPath(pd.get_center, stroke_color=C3, stroke_width=4)
        read = always_redraw(lambda: T(f"slope = {deriv(f, x.get_value()):+.2f}", SMALL, C3)
                             .to_edge(RIGHT, buff=0.3).shift(UP * 2.2))
        self.add(trace, tan, dot, pd, read)
        self.caption("At each x, measure the slope of f…", wait=0.2)
        self.play(x.animate.set_value(-1), run_time=2.5, rate_func=linear)
        self.caption("Peak: slope 0, so f′ crosses zero.", wait=0.2)
        self.wait(1)
        self.play(x.animate.set_value(1), run_time=3.5, rate_func=linear)
        self.caption("Going downhill: slope negative, f′ below the axis.", wait=0.2)
        self.play(x.animate.set_value(2.0), run_time=2.5, rate_func=linear)
        self.caption("Plot those slopes as heights: that's the graph of f′.", color=HI, wait=2.5)
        self.ending("Where is your f flat, rising, falling?")
