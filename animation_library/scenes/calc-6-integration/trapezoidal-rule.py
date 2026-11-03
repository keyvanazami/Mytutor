import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "trapezoidal-rule",
    "title": "The trapezoidal rule",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 6: Integration and accumulation of change",
    "ced_topics": ["6.2"],
    "concept": "the trapezoidal rule approximates area with trapezoids, each (left height + right height)/2 × width, and works from a table of values",
    "description": "Trapezoids under a curve through table points (0, 2), (1, 3), (3, 4), (4, 3) with unequal widths; each area is computed as average height × width and added.",
    "tags": ["trapezoidal rule", "trapezoid", "approximation", "table of values", "area under a curve", "unequal subintervals", "numerical integration"],
    "aliases": ["trapezoid sum", "approximate the integral from a table"],
    "example": "table x: 0, 1, 3, 4; f: 2, 3, 4, 3",
}


class TrapezoidalRule(BoardScene):
    def construct(self):
        self.title("Trapezoidal rule")
        ax, nums = board_axes((0, 4.5, 1), (0, 5, 1), x_len=6.6, y_len=4.4)
        VGroup(ax, nums).shift(LEFT * 3 + DOWN * 0.3)
        xs, ys = [0, 1, 3, 4], [2, 3, 4, 3]
        self.play(Create(ax), FadeIn(nums), run_time=1)
        dots = VGroup(*[Dot(ax.c2p(x, y), color=C1) for x, y in zip(xs, ys)])
        self.play(FadeIn(dots))
        self.caption("Only a table of values? Join the points with straight tops.")
        lines = VGroup()
        parts = []
        for i in range(3):
            a, b = xs[i], xs[i + 1]
            poly = Polygon(ax.c2p(a, 0), ax.c2p(a, ys[i]), ax.c2p(b, ys[i + 1]), ax.c2p(b, 0),
                           color=[C2, C3, HI][i], fill_opacity=0.4, stroke_width=2)
            area = (ys[i] + ys[i + 1]) / 2 * (b - a)
            parts.append(T(f"({ys[i]} + {ys[i+1]})/2 × {b - a} = {area:g}", SMALL, [C2, C3, HI][i]))
            lines.add(poly)
        panel = side_panel(*parts, T("total = 2.5 + 7 + 3.5 = 13", MID, CHALK), center_x=3.8)
        for i in range(3):
            self.play(DrawBorderThenFill(lines[i]), Write(panel[i]), run_time=1.2)
            self.wait(0.8)
        self.caption("Each trapezoid: average of the two heights × its width.")
        self.play(Write(panel[3]))
        self.caption("Widths can differ, so use each one's own width.", color=HI, wait=2.5)
        self.ending("What are the widths and heights in your table?")
