import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "describing-distributions",
    "title": "Describing a distribution: shape, center, spread, outliers",
    "courses": ["AP Statistics"],
    "unit": "Stats 1: Exploring one-variable data",
    "ced_topics": ["1.5", "1.6"],
    "concept": "Describe a quantitative distribution by its shape, center, spread and any unusual values, always in the context of the data",
    "description": "A histogram of 37 students' commute times is described piece by piece: skewed right (the long tail is lit), center (median about 14 minutes), spread (range and IQR), and an outlier near 47 minutes.",
    "tags": ["describe a distribution", "shape center spread", "skewed right", "skewed left", "symmetric", "histogram", "outlier", "unimodal", "SOCS"],
    "aliases": ["SOCS", "shape outliers center spread", "describe the histogram", "what does skewed mean"],
    "example": "commute times of 37 students",
}


class DescribingDistributions(BoardScene):
    def construct(self):
        self.title("Describing a distribution")
        ax, nums = board_axes((0, 55, 10), (0, 12, 2), x_len=6.8, y_len=4.4, x_label="minutes", y_label="students")
        VGroup(ax, nums).shift(LEFT * 3.1 + DOWN * 0.3)
        counts = [3, 8, 11, 7, 4, 2, 1, 0, 0, 1]
        bars = hist_bars(ax, [5 * i for i in range(10)], counts, 5)
        self.play(Create(ax), FadeIn(nums), run_time=1)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.1), run_time=1.6)
        self.caption("Commute times of 37 students.", wait=1)

        tail = VGroup(*bars[4:8])
        s1 = T("Shape: skewed right", MID, C3)
        self.play(tail.animate.set_fill(C3, 0.8), Write(side_panel(s1)), run_time=1)
        self.caption("The long tail points right, toward the big values.", wait=1.5)
        self.play(tail.animate.set_fill(C1, 0.6), run_time=0.5)

        med = DashedLine(ax.c2p(13.6, 0), ax.c2p(13.6, 11.5), color=HI, stroke_width=3)
        s2 = T("Center: median ≈ 14 min", MID, HI)
        panel = side_panel(s1.copy(), s2)
        self.play(Create(med), ReplacementTransform(s1, panel[0]), Write(panel[1]), run_time=1)
        self.caption("Half the students take less than about 14 minutes.", wait=1.5)

        s3 = T("Spread: IQR ≈ 10 min", MID, C2)
        panel2 = side_panel(panel[0].copy(), panel[1].copy(), s3)
        self.play(ReplacementTransform(panel, VGroup(*panel2[:2])), Write(panel2[2]), run_time=1)
        self.caption("Middle half of the times sit within about 10 minutes.", wait=1.5)

        out = bars[-1]
        ring = SurroundingRectangle(out, color=C3, buff=0.08)
        s4 = T("Outlier: one near 47 min", MID, C3)
        panel3 = side_panel(*[m.copy() for m in panel2], s4)
        self.play(ReplacementTransform(panel2, VGroup(*panel3[:3])), Write(panel3[3]), Create(ring), run_time=1)
        self.caption("Say all four, in context: minutes of commute.", color=HI, wait=2)
        self.ending("Describe yours: shape, center, spread, outliers.")
