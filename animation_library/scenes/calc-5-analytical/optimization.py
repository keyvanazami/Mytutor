import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "optimization",
    "title": "Optimization: the open-top box",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 5: Analytical applications of differentiation",
    "ced_topics": ["5.10", "5.11", "5.2"],
    "concept": "optimization: write the quantity to maximize as a function of one variable, find critical points where its derivative is zero, and check endpoints (candidates test / extreme value theorem)",
    "description": "Squares of side x are cut from a 12 by 12 sheet to fold an open box; volume V(x) = x(12 − 2x)² is graphed as x changes, peaking where V′(x) = 0 at x = 2, with endpoints 0 and 6 giving zero.",
    "tags": ["optimization", "maximize", "minimize", "box problem", "critical point", "closed interval method", "candidates test", "extreme value theorem", "absolute maximum"],
    "aliases": ["maximum volume", "word problem max min", "absolute extrema on a closed interval"],
    "example": "12 × 12 sheet, V(x) = x(12 − 2x)²",
}


class Optimization(BoardScene):
    def construct(self):
        self.title("Optimization")
        x = ValueTracker(1.0)
        sc = 0.32
        center = LEFT * 4 + DOWN * 0.2
        def sheet():
            a = x.get_value() * sc
            big = Square(12 * sc, color=GREY_B, stroke_width=3).move_to(center)
            cuts = VGroup(*[Square(a, color=C3, fill_opacity=0.7, stroke_width=0).move_to(center + np.array([sx * (6 * sc - a / 2), sy * (6 * sc - a / 2), 0]))
                            for sx in (-1, 1) for sy in (-1, 1)])
            base = Square(12 * sc - 2 * a, color=C1, fill_opacity=0.25).move_to(center)
            lab = T(f"x = {x.get_value():.1f}", SMALL, C3).next_to(big, DOWN, buff=0.15)
            return VGroup(big, base, cuts, lab)
        sh = always_redraw(sheet)
        self.add(sh)
        self.caption("Cut x × x squares from a 12 × 12 sheet and fold up the sides.")
        V = lambda t: t * (12 - 2 * t) ** 2
        ax, nums = board_axes((0, 6, 1), (0, 140, 40), x_len=5.4, y_len=3.8, size=18, y_label="V")
        VGroup(ax, nums).shift(RIGHT * 2.9 + DOWN * 0.2)
        g = ax.plot(V, x_range=[0, 6], color=C1, stroke_width=3)
        eq = T("V(x) = x(12 − 2x)²", MID, C1).next_to(ax, UP, buff=0.2)
        self.play(Create(ax), FadeIn(nums), Write(eq))
        dot = always_redraw(lambda: Dot(ax.c2p(x.get_value(), V(x.get_value())), color=HI))
        self.add(dot)
        self.play(Create(g), run_time=1)
        self.play(x.animate.set_value(5), run_time=3)
        self.play(x.animate.set_value(2), run_time=2)
        self.caption("Highest point: V′(x) = 0 there (x = 2, V = 128).")
        self.caption("Check the endpoints too: x = 0 and x = 6 give V = 0.", wait=2)
        self.caption("Write it in one variable, set the derivative to 0, compare candidates.", color=HI, wait=2.5)
        self.ending("What quantity are you maximizing, in one variable?")
