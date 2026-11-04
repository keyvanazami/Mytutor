import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "residuals-r-squared",
    "title": "Residuals, residual plots and r²",
    "courses": ["AP Statistics"],
    "unit": "Stats 2: Exploring two-variable data",
    "ced_topics": ["2.7", "2.8", "2.9"],
    "concept": "A residual is actual − predicted (y − ŷ); a residual plot with no pattern means a line fits, a curve means it doesn't; r² is the fraction of the variation in y explained by the line",
    "description": "Each point's residual is drawn as a vertical segment to the line, one is computed (91 − 88 = 3), the residuals drop onto a residual plot that scatters randomly around 0, a curved data set shows a U pattern instead, and r² = 0.97 is read as 97% of the variation explained.",
    "tags": ["residual", "residual plot", "actual minus predicted", "y − ŷ", "coefficient of determination", "r squared", "r²", "appropriate linear model", "pattern in residuals", "standard deviation of residuals"],
    "aliases": ["how to find a residual", "is a linear model appropriate", "interpret r squared"],
    "example": "hours vs score, residual 91 − 88 = 3, r² = 0.97",
}


class ResidualsRSquared(BoardScene):
    def construct(self):
        self.title("Residuals and r²")
        ax, nums = board_axes((0, 8, 1), (40, 100, 10), x_len=5.6, y_len=3.1, x_label="hours", y_label="score", size=18)
        VGroup(ax, nums).move_to([-3.4, 1.0, 0])
        xs = np.array([1, 2, 2, 3, 4, 4, 5, 6, 6, 7])
        ys = np.array([60, 61, 66, 69, 76, 75, 80, 89, 91, 93])
        b, a = np.polyfit(xs, ys, 1)
        f = lambda x: a + b * x
        dots = VGroup(*[Dot(ax.c2p(x, y), radius=0.07, color=C1) for x, y in zip(xs, ys)])
        line = Line(ax.c2p(0.3, f(0.3)), ax.c2p(7.7, f(7.7)), color=HI, stroke_width=3)
        self.play(Create(ax), FadeIn(nums), FadeIn(dots), Create(line), run_time=1.4)
        segs = VGroup(*[Line(ax.c2p(x, y), ax.c2p(x, f(x)), color=C3, stroke_width=3) for x, y in zip(xs, ys)])
        self.play(LaggedStart(*[Create(s) for s in segs], lag_ratio=0.1), run_time=1.2)
        ex = side_panel(T("residual = actual − predicted", SMALL, C3),
                        T(f"at 6 h: 91 − {f(6):.0f} = {91 - f(6):.0f}", SMALL, C3), center_x=4.3, top=2.7, width=4.6)
        self.play(Write(ex), Indicate(dots[8], color=C3))
        self.caption("Above the line: positive. Below: negative.", wait=1.3)

        rax, rnums = board_axes((0, 8, 1), (-6, 6, 3), x_len=5.6, y_len=1.9, x_label="hours", y_label="residual", size=18)
        VGroup(rax, rnums).move_to([-3.4, -2.1, 0])
        res = ys - f(xs)
        rdots = VGroup(*[Dot(rax.c2p(x, r), radius=0.07, color=C3) for x, r in zip(xs, res)])
        self.play(Create(rax), FadeIn(rnums), run_time=0.8)
        self.play(*[TransformFromCopy(s, d) for s, d in zip(segs, rdots)], run_time=1.4)
        self.caption("Residual plot: random scatter around 0, so a line fits.", wait=1.5)

        bent = VGroup(*[Dot(rax.c2p(x, 0.7 * (x - 4) ** 2 - 3.5), radius=0.07, color=C4) for x in np.linspace(0.6, 7.4, 10)])
        warn = T("a U shape = curved data,", SMALL, C4)
        warn2 = T("a line is the wrong model", SMALL, C4)
        ex2 = side_panel(ex[0].copy(), ex[1].copy(), warn, warn2, center_x=4.3, top=2.7, width=4.6)
        self.play(Transform(rdots, bent), ReplacementTransform(ex, VGroup(*ex2[:2])), Write(VGroup(warn, warn2)), run_time=1.3)
        self.wait(1.2)
        r2 = np.corrcoef(xs, ys)[0, 1] ** 2
        r2t = T(f"r² = {r2:.2f}", BIG, HI)
        r2w = T(f"{r2 * 100:.0f}% of the variation in score", SMALL, HI)
        r2w2 = T("is explained by hours studied", SMALL, HI)
        ex3 = side_panel(*[m.copy() for m in ex2[:2]], r2t, r2w, r2w2, center_x=4.3, top=2.7, width=4.6)
        self.play(FadeOut(VGroup(warn, warn2)), FadeOut(rdots), ReplacementTransform(VGroup(*ex2[:2]), VGroup(*ex3[:2])), run_time=0.6)
        self.play(Write(VGroup(*ex3[2:])), run_time=1.3)
        self.caption("r² close to 1: the line explains most of the ups and downs.", color=HI, wait=2)
        self.ending("Check the residual plot before trusting the line.")
