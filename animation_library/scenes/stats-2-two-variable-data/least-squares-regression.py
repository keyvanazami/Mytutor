import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "least-squares-regression",
    "title": "The least-squares regression line: slope and intercept in context",
    "courses": ["AP Statistics"],
    "unit": "Stats 2: Exploring two-variable data",
    "ced_topics": ["2.6", "2.8"],
    "concept": "The least-squares line ŷ = a + bx makes the sum of squared residuals as small as possible, passes through (x̄, ȳ), and its slope is the predicted change in y per one unit of x",
    "description": "Hours studied vs test score: a line is tilted until the squared residuals are smallest, landing on ŷ = 52 + 6x through (x̄, ȳ); a slope triangle reads '6 more points per extra hour' and a prediction at 5 hours gives 82.",
    "tags": ["least-squares regression line", "LSRL", "line of best fit", "slope interpretation", "y-intercept interpretation", "predicted value", "y-hat", "regression equation", "extrapolation"],
    "aliases": ["interpret the slope", "line of best fit", "regression line equation", "predict y from x"],
    "example": "hours studied vs test score, ŷ = 52 + 6x",
}


class LeastSquaresRegression(BoardScene):
    def construct(self):
        self.title("Least-squares regression line")
        ax, nums = board_axes((0, 8, 1), (40, 100, 10), x_len=6.2, y_len=4.8, x_label="hours", y_label="score")
        VGroup(ax, nums).shift(LEFT * 3.0 + DOWN * 0.3)
        # ax.c2p expects y from 40: work in shifted coordinates
        xs = np.array([1, 2, 2, 3, 4, 4, 5, 6, 6, 7])
        ys = np.array([60, 61, 66, 69, 76, 75, 80, 89, 91, 93])
        b, a = np.polyfit(xs, ys, 1)
        P = lambda x, y: ax.c2p(x, y)
        dots = VGroup(*[Dot(P(x, y), radius=0.08, color=C1) for x, y in zip(xs, ys)])
        self.play(Create(ax), FadeIn(nums), LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.08), run_time=1.6)

        slope = ValueTracker(1.5)
        xb, yb = xs.mean(), ys.mean()
        line = always_redraw(lambda: Line(P(0.3, yb + slope.get_value() * (0.3 - xb)), P(7.7, yb + slope.get_value() * (7.7 - xb)), color=HI, stroke_width=4))
        sq = always_redraw(lambda: VGroup(*[Line(P(x, y), P(x, yb + slope.get_value() * (x - xb)), color=C3, stroke_width=3)
                                            for x, y in zip(xs, ys)]))
        def sse():
            return float(np.sum((ys - (yb + slope.get_value() * (xs - xb))) ** 2))
        sse_t = always_redraw(lambda: side_panel(T(f"sum of squared residuals = {sse():.0f}", SMALL, C3)))
        self.play(Create(line), Create(sq), FadeIn(sse_t))
        self.caption("Tilt the line: keep the squared misses as small as possible.", wait=0)
        self.play(slope.animate.set_value(10), run_time=2)
        self.play(slope.animate.set_value(b), run_time=2)
        self.wait(0.5)
        sse_t.clear_updaters()
        eq = T(f"ŷ = {a:.0f} + {b:.0f}x", BIG, HI)
        cen = Dot(P(xb, yb), radius=0.11, color=C2)
        cl = T("(x̄, ȳ)", SMALL, C2).next_to(cen, UP + LEFT, buff=0.08)
        panel = side_panel(sse_t[0].copy(), eq)
        self.play(ReplacementTransform(sse_t, panel[0]), Write(panel[1]), FadeIn(cen), Write(cl), FadeOut(sq))
        self.caption("Least squares: it always goes through the mean point.", wait=1.3)

        f = lambda x: a + b * x
        run = Line(P(2, f(2)), P(3, f(2)), color=C2, stroke_width=4)
        rise = Line(P(3, f(2)), P(3, f(3)), color=C2, stroke_width=4)
        s_t = T("slope: +6 points per extra hour", MID, C2)
        i_t = T("intercept 52: score at 0 hours", SMALL)
        p_t = T(f"5 hours: 52 + 6(5) = 82", MID, HI)
        panel2 = side_panel(panel[0].copy(), panel[1].copy(), s_t, i_t, p_t)
        self.play(ReplacementTransform(panel, VGroup(*panel2[:2])), Create(run), Create(rise), Write(s_t), run_time=1.2)
        self.caption("Slope = predicted change in y for each 1 more x.", wait=1.3)
        self.play(Write(i_t), run_time=0.8)
        guide = DashedLine(P(5, 40), P(5, f(5)), color=HI, stroke_width=2)
        self.play(Write(p_t), Create(guide), run_time=1)
        self.caption("Predict inside the data's range; outside is extrapolation.", color=HI, wait=2)
        self.ending("Interpret slope in context: per one unit of x.")
