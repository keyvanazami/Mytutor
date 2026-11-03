import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "concavity",
    "title": "Concavity, inflection points and the second derivative test",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 5: Analytical applications of differentiation",
    "ced_topics": ["5.6", "5.7", "5.9"],
    "concept": "concavity: f″ > 0 means concave up (slopes increasing), f″ < 0 concave down; an inflection point is where concavity changes; second derivative test for extrema",
    "description": "A tangent line rolls along a cubic: its slope decreases on the concave-down part and increases on the concave-up part, flipping at the inflection point; then cup/frown pictures for the second derivative test.",
    "tags": ["concavity", "concave up", "concave down", "inflection point", "second derivative", "second derivative test", "f double prime"],
    "aliases": ["point of inflection", "where is f concave up", "f'' test"],
    "example": "f(x) = x³ − 3x",
}


class Concavity(BoardScene):
    def construct(self):
        self.title("Concavity: how the slope is changing")
        ax = Axes(x_range=[-2.3, 2.3, 1], y_range=[-2.5, 2.5, 1], x_length=8, y_length=4.4,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(LEFT * 1.6 + DOWN * 0.3)
        f = lambda x: x ** 3 - 3 * x
        down = ax.plot(f, x_range=[-2.1, 0], color=C3, stroke_width=5)
        up = ax.plot(f, x_range=[0, 2.1], color=C2, stroke_width=5)
        self.play(Create(ax), Create(down), Create(up), run_time=1.5)
        x = ValueTracker(-1.9)
        tan = always_redraw(lambda: tangent_line(ax, f, x.get_value(), 2.0, HI))
        read = always_redraw(lambda: T(f"slope {deriv(f, x.get_value()):+.1f}", SMALL, HI).to_corner(UR, buff=0.5).shift(DOWN * 0.7))
        self.add(tan, read)
        self.caption("Left part: slopes keep going DOWN → concave down (f″ < 0).", wait=0.2)
        self.play(x.animate.set_value(0), run_time=3, rate_func=linear)
        ip = Dot(ax.c2p(0, 0), color=HI, radius=0.11)
        il = T("inflection point", SMALL, HI).next_to(ip, UR, buff=0.1)
        self.play(FadeIn(ip), Write(il))
        self.caption("Concavity flips here: f″ changes sign.", wait=1.2)
        self.caption("Right part: slopes keep going UP → concave up (f″ > 0).", wait=0.2)
        self.play(x.animate.set_value(1.9), run_time=3, rate_func=linear)
        tests = side_panel(T("f′ = 0 and f″ > 0 → min (cup)", SMALL, C2), T("f′ = 0 and f″ < 0 → max (frown)", SMALL, C3), top=-1.6, center_x=4.4, width=4.6)
        self.play(Write(tests))
        self.caption("Second derivative test for critical points.", color=HI, wait=2.5)
        self.ending("Where does your f″ change sign?")
