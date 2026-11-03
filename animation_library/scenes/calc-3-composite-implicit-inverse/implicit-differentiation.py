import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "implicit-differentiation",
    "title": "Implicit differentiation on a circle",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 3: Composite, implicit and inverse functions",
    "ced_topics": ["3.2"],
    "concept": "implicit differentiation: differentiate both sides with respect to x, treating y as a function of x (chain rule gives dy/dx), then solve for dy/dx",
    "description": "On the circle x² + y² = 25, both sides are differentiated (2x + 2y·dy/dx = 0) to get dy/dx = −x/y; a tangent line moving round the circle confirms the slope at (3, 4) is −3/4.",
    "tags": ["implicit differentiation", "dy/dx", "circle", "chain rule", "related", "solve for dy/dx", "tangent line"],
    "aliases": ["differentiate y with respect to x", "y is not by itself", "implicit derivative"],
    "example": "x² + y² = 25 at (3, 4)",
}


class ImplicitDifferentiation(BoardScene):
    def construct(self):
        self.title("Implicit differentiation")
        ax, nums = board_axes((-6, 6, 2), (-6, 6, 2), x_len=5.2, y_len=5.2, size=20)
        VGroup(ax, nums).shift(LEFT * 3.4 + DOWN * 0.3)
        circ = ax.plot_parametric_curve(lambda t: [5 * np.cos(t), 5 * np.sin(t)], t_range=[0, TAU], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(circ), run_time=1.5)
        steps = side_panel(
            T("x² + y² = 25", MID, C1),
            T("2x + 2y · dy/dx = 0", MID),
            T("dy/dx = −x / y", MID, HI),
            T("at (3, 4):  −3/4", MID, C3),
            center_x=3.4,
        )
        self.play(Write(steps[0]))
        self.caption("y isn't alone, so differentiate both sides as they are.")
        self.play(Write(steps[1]))
        self.caption("y depends on x, so d/dx (y²) = 2y · dy/dx (chain rule).")
        self.play(Write(steps[2]))
        self.caption("Then solve for dy/dx.", wait=1)
        t = ValueTracker(0.3)
        def tan():
            a = t.get_value()
            p = np.array(ax.c2p(5 * np.cos(a), 5 * np.sin(a)))
            d = np.array([-np.sin(a), np.cos(a), 0])
            return Line(p - d * 1.3, p + d * 1.3, color=C3, stroke_width=3)
        tl = always_redraw(tan)
        dot = always_redraw(lambda: Dot(ax.c2p(5 * np.cos(t.get_value()), 5 * np.sin(t.get_value())), color=HI))
        self.add(tl, dot)
        self.play(t.animate.set_value(np.arctan2(4, 3)), run_time=1.5)
        self.play(Write(steps[3]))
        self.caption("The tangent at (3, 4) does have slope −3/4.", color=HI, wait=2.5)
        self.ending("Differentiate each term of yours; tag every y with dy/dx.")
