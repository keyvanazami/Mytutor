import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "antiderivatives",
    "title": "Antiderivatives and the + C",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 6: Integration and accumulation of change",
    "ced_topics": ["6.8"],
    "concept": "indefinite integrals: an antiderivative undoes the derivative, basic rules (power rule reversed), and the + C because a whole family of shifted curves share the same slopes",
    "description": "A family of curves x² + C stacked vertically all have the same tangent slope 2x at each x; then the reverse power rule ∫xⁿ dx = xⁿ⁺¹/(n + 1) + C with a check by differentiating.",
    "tags": ["antiderivative", "indefinite integral", "+ C", "constant of integration", "reverse power rule", "integration rules", "family of functions"],
    "aliases": ["why plus c", "integrate x to the n", "undo the derivative"],
    "example": "∫ 2x dx = x² + C, ∫ x³ dx",
}


class Antiderivatives(BoardScene):
    def construct(self):
        self.title("Antiderivatives: undo the derivative")
        ax = Axes(x_range=[-2.2, 2.2, 1], y_range=[-2, 5, 1], x_length=5.6, y_length=4.6,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(LEFT * 3.4 + DOWN * 0.3)
        self.play(Create(ax))
        fam = VGroup(*[ax.plot(lambda x, c=c: x * x + c, x_range=[-2.0, 2.0], color=col, stroke_width=3)
                       for c, col in zip((-1, 0, 1, 2), (C4, C1, C2, C3))])
        self.play(LaggedStart(*[Create(c) for c in fam], lag_ratio=0.3), run_time=2)
        tans = VGroup(*[tangent_line(ax, lambda x, c=c: x * x + c, 1, 1.4, HI) for c in (-1, 0, 1, 2)])
        self.play(Create(tans))
        self.caption("x² − 1, x², x² + 1, x² + 2: same slope 2x at every x.")
        panel = side_panel(
            T("∫ 2x dx = x² + C", BIG, HI),
            T("∫ xⁿ dx = xⁿ⁺¹ / (n + 1) + C", MID),
            T("∫ x³ dx = x⁴/4 + C", MID, C2),
            T("check: (x⁴/4)′ = x³ ✓", MID, C3),
            center_x=3.5,
        )
        self.play(Write(panel[0]))
        self.caption("So the antiderivative is a whole family: + C.", wait=1.5)
        self.play(Write(panel[1]))
        self.caption("Reverse power rule: add one to the power, divide by it.")
        self.play(Write(panel[2]))
        self.play(Write(panel[3]))
        self.caption("Always check by differentiating your answer.", color=HI, wait=2.5)
        self.ending("What function has your integrand as its derivative?")
