import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "scatterplots-correlation",
    "title": "Scatterplots and the correlation r",
    "courses": ["AP Statistics"],
    "unit": "Stats 2: Exploring two-variable data",
    "ced_topics": ["2.4", "2.5"],
    "concept": "Describe a scatterplot by direction, form, strength and unusual points; the correlation r (−1 to 1) measures the direction and strength of a linear relationship only",
    "description": "Point clouds morph through r = 0.95, 0.5, 0, −0.8 so strength and direction can be seen, then a perfect curve with r near 0 shows r only measures straight-line association.",
    "tags": ["scatterplot", "correlation", "correlation coefficient", "r", "direction form strength", "positive association", "negative association", "linear relationship", "correlation is not causation"],
    "aliases": ["what does r mean", "strong vs weak correlation", "describe the scatterplot"],
    "example": "point clouds with r = 0.95, 0.5, 0, −0.8 and a parabola",
}


class ScatterplotsCorrelation(BoardScene):
    def construct(self):
        self.title("Scatterplots and correlation")
        ax, nums = board_axes((0, 10, 2), (0, 10, 2), x_len=5.6, y_len=5.0)
        VGroup(ax, nums).shift(LEFT * 3.3 + DOWN * 0.4)
        self.play(Create(ax), FadeIn(nums), run_time=1)
        rng = np.random.default_rng(7)
        zx, zn = rng.standard_normal(40), rng.standard_normal(40)
        zx, zn = (zx - zx.mean()) / zx.std(), zn - np.polyfit(zx, zn, 1)[0] * zx
        zn = (zn - zn.mean()) / zn.std()

        def cloud(r):
            ys = r * zx + np.sqrt(1 - r * r) * zn
            return VGroup(*[Dot(ax.c2p(5 + 1.5 * a, 5 + 1.5 * b), radius=0.07, color=C1) for a, b in zip(zx, ys)])

        dots, lab = None, None
        for r, words in ((0.95, "strong, positive, linear"), (0.5, "moderate, positive"), (0.0, "no linear association"), (-0.8, "strong, negative, linear")):
            new = cloud(r)
            t = side_panel(T(f"r = {r:g}", BIG, HI), T(words, MID))
            if dots is None:
                self.play(LaggedStart(*[FadeIn(d) for d in new], lag_ratio=0.02), Write(t), run_time=1.2)
            else:
                self.play(Transform(dots, new), ReplacementTransform(lab, t), run_time=1.3)
            dots = dots or new
            lab = t
            self.caption({0.95: "Points hug a rising line: r near 1.", 0.5: "Looser cloud: r is smaller.",
                          0.0: "No upward or downward trend: r near 0.", -0.8: "Falling trend: r is negative."}[r], wait=1.3)

        xs = np.linspace(-1.8, 1.8, 40)
        curve = VGroup(*[Dot(ax.c2p(5 + 1.5 * a, 1.0 + 2.4 * a * a), radius=0.07, color=C3) for a in xs])
        t = side_panel(T("r ≈ 0", BIG, C3), T("but a clear curve!", MID, C3))
        self.play(Transform(dots, curve), ReplacementTransform(lab, t), run_time=1.3)
        self.caption("r only measures straight-line relationships. Always plot first.", color=HI, wait=2)
        self.ending("Describe direction, form, strength, unusual points.")
