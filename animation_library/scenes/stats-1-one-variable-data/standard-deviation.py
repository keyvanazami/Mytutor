import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "standard-deviation",
    "title": "Standard deviation: typical distance from the mean",
    "courses": ["AP Statistics"],
    "unit": "Stats 1: Exploring one-variable data",
    "ced_topics": ["1.7"],
    "concept": "Standard deviation measures spread as roughly the typical distance of values from the mean: square the deviations, add, divide by n − 1, take the square root",
    "description": "For 2, 4, 4, 5, 7, 8 (mean 5) each deviation is drawn as an arrow from the mean, squared into a box, summed to 24, divided by n − 1 = 5 and square-rooted to s ≈ 2.19.",
    "tags": ["standard deviation", "variance", "deviation from the mean", "spread", "n − 1", "sample standard deviation", "measures of spread", "sum of squared deviations"],
    "aliases": ["how to calculate standard deviation", "what does standard deviation mean", "why divide by n minus 1"],
    "example": "2, 4, 4, 5, 7, 8",
}


class StandardDeviation(BoardScene):
    def construct(self):
        self.title("Standard deviation")
        data = [2, 4, 4, 5, 7, 8]
        nl, nums = number_line(0, 10, 1, length=8)
        VGroup(nl, nums).move_to([-2.6, -1.8, 0])
        dots = dot_plot(nl, data)
        self.play(Create(nl), FadeIn(nums), LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.1), run_time=1.3)
        mline = DashedLine(nl.n2p(5) + DOWN * 0.1, nl.n2p(5) + UP * 3.4, color=HI, stroke_width=3)
        mlab = T("mean = 5", SMALL, HI).next_to(mline, UP, buff=0.08)
        self.play(Create(mline), Write(mlab))
        self.caption("How far is a typical value from the mean?", wait=1)

        arrows = VGroup()
        for i, (d, v) in enumerate(zip(dots, data)):
            y = 1.0 + 0.32 * i
            start, end = nl.n2p(5) + UP * y, nl.n2p(v) + UP * y
            if v == 5:
                arrows.add(Dot(start, radius=0.05, color=C2))
            else:
                arrows.add(Arrow(start, end, buff=0, color=C2 if v > 5 else C1, stroke_width=4, tip_length=0.15))
        self.play(LaggedStart(*[GrowArrow(a) if isinstance(a, Arrow) else FadeIn(a) for a in arrows], lag_ratio=0.15), run_time=1.5)
        devs = T("deviations: −3, −1, −1, 0, 2, 3", SMALL)
        panel = side_panel(devs, center_x=4.0, top=2.6, width=5.4)
        self.play(Write(panel))
        self.caption("They add to zero, so square them first.", wait=1.2)

        sq = T("squares: 9 + 1 + 1 + 0 + 4 + 9 = 24", SMALL)
        var = row(T("variance =", SMALL), frac("24", "n − 1", SMALL), T("=", SMALL), frac("24", "5", SMALL), T("= 4.8", SMALL))
        s = T("s = √4.8 ≈ 2.19", MID, HI)
        panel2 = side_panel(devs.copy(), sq, var, s, center_x=4.0, top=2.6, width=5.4)
        self.play(ReplacementTransform(panel, panel2[0]), Write(panel2[1]), run_time=1)
        self.play(Write(panel2[2]), run_time=1)
        self.caption("Average squared distance (divide by n − 1 for a sample)...", wait=1)
        self.play(Write(panel2[3]), run_time=1)
        band = Rectangle(width=nl.n2p(7.19)[0] - nl.n2p(2.81)[0], height=0.25, color=HI, fill_opacity=0.25, stroke_width=0)
        band.move_to((nl.n2p(2.81) + nl.n2p(7.19)) / 2 + UP * 0.25)
        self.play(FadeIn(band))
        self.caption("...then square root: values are typically about 2.2 from the mean.", color=HI, wait=2)
        self.ending("Bigger s means more spread out.")
