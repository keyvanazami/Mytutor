import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "normal-distribution-empirical-rule",
    "title": "The normal distribution and the 68-95-99.7 rule",
    "courses": ["AP Statistics"],
    "unit": "Stats 1: Exploring one-variable data",
    "ced_topics": ["1.10", "5.2"],
    "concept": "In a normal distribution about 68% of values lie within 1 SD of the mean, 95% within 2 SD and 99.7% within 3 SD; areas under the curve are proportions",
    "description": "Heights with mean 64 in and SD 3 in: the bell curve is shaded within 1, 2 and 3 SDs (68%, 95%, 99.7%), then the area above 70 inches (z = 2) is shaded as about 2.5%.",
    "tags": ["normal distribution", "empirical rule", "68-95-99.7", "bell curve", "normal model", "area under the normal curve", "normalcdf", "percent within standard deviations", "proportion"],
    "aliases": ["68 95 99.7 rule", "normal curve percentages", "what percent are above"],
    "example": "heights, mean 64 in, SD 3 in; P(height > 70)",
}


class NormalDistributionEmpiricalRule(BoardScene):
    def construct(self):
        self.title("Normal distribution: 68-95-99.7")
        ax, labs = normal_axes(64, 3, x_len=11, y_len=3.6)
        g = VGroup(ax, labs).shift(DOWN * 0.8)
        curve = bell(ax)
        self.play(Create(ax), FadeIn(labs), Create(curve), run_time=1.5)
        self.caption("Heights: mean 64 in, SD 3 in.", wait=1)

        area = None
        pct = None
        for k, p, col in ((1, "68%", C2), (2, "95%", HI), (3, "99.7%", C3)):
            new = ax.get_area(curve, x_range=[-k, k], color=col, opacity=0.45)
            t = T(f"{p} within {k} SD: {64 - 3 * k} to {64 + 3 * k} in", MID, col).move_to([0, 2.3, 0])
            if area is None:
                self.play(FadeIn(new), Write(t), run_time=1)
            else:
                self.play(ReplacementTransform(area, new), ReplacementTransform(pct, t), run_time=1)
            area, pct = new, t
            self.wait(1.2)
        self.play(FadeOut(area), FadeOut(pct))

        tail = ax.get_area(curve, x_range=[2, 3.8], color=C3, opacity=0.7)
        mid = ax.get_area(curve, x_range=[-2, 2], color=HI, opacity=0.25)
        self.play(FadeIn(mid), run_time=0.6)
        self.caption("How many are taller than 70 in? That's z = 2.", wait=1)
        self.play(FadeIn(tail))
        q = T("(100% − 95%) ÷ 2 = 2.5%", MID, C3).move_to([0, 2.3, 0])
        self.play(Write(q))
        self.caption("Area is proportion: about 2.5% are taller than 70 in.", color=HI, wait=2)
        self.ending("Sketch the curve and shade the area you want.")
