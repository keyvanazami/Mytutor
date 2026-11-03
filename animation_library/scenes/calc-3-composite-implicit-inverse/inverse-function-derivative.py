import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "inverse-function-derivative",
    "title": "Derivatives of inverse functions",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 3: Composite, implicit and inverse functions",
    "ced_topics": ["3.3", "3.4"],
    "concept": "the derivative of an inverse function: reflecting over y = x swaps rise and run, so (f⁻¹)′(b) = 1 / f′(a) where f(a) = b; inverse trig derivatives",
    "description": "f(x) = x³/4 + 1 and its mirror image over y = x; the tangent at (2, 3) has slope 3, and the mirrored tangent at (3, 2) has slope 1/3. Then the formula and arctan′ = 1/(1 + x²).",
    "tags": ["inverse function", "derivative of inverse", "reciprocal slope", "reflection", "y = x", "arcsin", "arctan", "inverse trig derivatives"],
    "aliases": ["f inverse prime", "derivative of arctan", "slope of the inverse"],
    "example": "f(x) = x³/4 + 1 at (2, 3)",
}


class InverseFunctionDerivative(BoardScene):
    def construct(self):
        self.title("Inverse functions: slopes flip")
        ax, nums = board_axes((-1, 5, 1), (-1, 5, 1), x_len=5.4, y_len=5.4, size=20)
        VGroup(ax, nums).shift(LEFT * 3.3 + DOWN * 0.3)
        f = lambda x: x ** 3 / 4 + 1
        g = ax.plot(f, x_range=[-1, 2.3], color=C1, stroke_width=4)
        mirror = DashedLine(ax.c2p(-1, -1), ax.c2p(5, 5), color=GREY_B)
        inv = ax.plot_parametric_curve(lambda t: [f(t), t], t_range=[-1, 2.3], color=C2, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)
        self.play(Create(mirror))
        self.play(TransformFromCopy(g, inv), run_time=1.5)
        self.caption("Reflect f over y = x to get f⁻¹.")
        t1 = tangent_line(ax, f, 2, 1.6, C3)
        p1 = Dot(ax.c2p(2, 3), color=HI)
        p2 = Dot(ax.c2p(3, 2), color=HI)
        a, b = np.array(ax.c2p(3, 2)), np.array([1, 3, 0]) / np.linalg.norm([1, 3, 0])
        b = np.array(ax.c2p(3 + 1e-3 * 3, 2 + 1e-3)) - a
        b = b / np.linalg.norm(b)
        t2 = Line(a - b * 0.8, a + b * 0.8, color=C3, stroke_width=3)
        info = side_panel(T("f′(2) = 3   at (2, 3)", MID, C1), T("(f⁻¹)′(3) = 1/3   at (3, 2)", MID, C2),
                          T("(f⁻¹)′(b) = 1 / f′(a)", BIG, HI), T("(arctan x)′ = 1 / (1 + x²)", MID), center_x=3.6)
        self.play(FadeIn(p1), Create(t1), Write(info[0]))
        self.caption("Rise 3, run 1 on f…", wait=1.5)
        self.play(FadeIn(p2), Create(t2), Write(info[1]))
        self.caption("…becomes rise 1, run 3 on the mirror image.")
        self.play(Write(info[2]))
        self.caption("Use the matching point: f(a) = b.", wait=1.5)
        self.play(Write(info[3]))
        self.caption("Inverse trig derivatives come from the same flip.", color=HI, wait=2.5)
        self.ending("Which point on f matches your point on the inverse?")
