import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "two-sample-t-test",
    "title": "Comparing two means: the two-sample t test",
    "courses": ["AP Statistics"],
    "unit": "Stats 7: Inference for quantitative data: means",
    "ced_topics": ["7.6", "7.7", "7.8", "7.9"],
    "concept": "To compare two independent groups, the statistic is the difference x̄1 − x̄2 over its standard error √(s1²/n1 + s2²/n2); a large t (small p-value) is evidence the population means differ",
    "description": "Plant heights with fertilizer A (n = 20, mean 24 cm, s = 4) and B (n = 20, mean 21, s = 5) are shown as two dot plots; the difference 3 cm, SE 1.43 and t = 2.09 are built, the two-sided p-value ≈ 0.04 is shaded under a t curve, and the conclusion is stated.",
    "tags": ["two-sample t test", "difference of means", "two-sample t interval", "comparing two groups", "standard error of the difference", "independent samples", "mu1 − mu2", "paired vs two-sample"],
    "aliases": ["compare two means", "is the difference significant", "two sample t formula"],
    "example": "fertilizer A 24 cm (s 4) vs B 21 cm (s 5), n = 20 each",
}


class TwoSampleTTest(BoardScene):
    def construct(self):
        self.title("Comparing two means")
        rng = np.random.default_rng(6)
        def sample(mu, sd):
            v = rng.normal(0, 1, 20)
            v = (v - v.mean()) / v.std(ddof=1) * sd + mu
            return np.round(v)
        a, b = sample(24, 4), sample(21, 5)
        nlA, numsA = number_line(10, 34, 2, length=7.5, size=18, label_every=2)
        nlB, numsB = number_line(10, 34, 2, length=7.5, size=18, label_every=2)
        VGroup(nlA, numsA).move_to([-2.6, 0.6, 0])
        VGroup(nlB, numsB).move_to([-2.6, -2.3, 0])
        dA, dB = dot_plot(nlA, a, color=C1, radius=0.07, gap=0.16), dot_plot(nlB, b, color=C2, radius=0.07, gap=0.16)
        la = T("A", MID, C1).next_to(nlA, LEFT, buff=0.3)
        lb = T("B", MID, C2).next_to(nlB, LEFT, buff=0.3)
        self.play(Create(nlA), Create(nlB), FadeIn(numsA), FadeIn(numsB), Write(la), Write(lb), run_time=1)
        self.play(FadeIn(dA, lag_ratio=0.05), FadeIn(dB, lag_ratio=0.05), run_time=1.5)
        mA = DashedLine(nlA.n2p(24), nlA.n2p(24) + UP * 1.6, color=C1)
        mB = DashedLine(nlB.n2p(21), nlB.n2p(21) + UP * 1.6, color=C2)
        self.play(Create(mA), Create(mB))
        self.caption("Fertilizer A: mean 24 cm. B: mean 21 cm. Real or chance?", wait=1.4)
        steps = side_panel(T("x̄A − x̄B = 3 cm", SMALL), T("SE = √(4²/20 + 5²/20) ≈ 1.43", SMALL),
                           row(T("t =", SMALL), frac("3 − 0", "1.43", SMALL), T("≈ 2.09", SMALL, C3)),
                           center_x=4.2, width=5.2, top=2.6, buff=0.3)
        for s in steps:
            self.play(Write(s), run_time=0.9)
        self.caption("How many SEs apart are the two means?", wait=1.2)
        ax = Axes(x_range=[-3.5, 3.5, 1], y_range=[0, 0.42, 0.1], x_length=5, y_length=1.5,
                  axis_config={"color": GREY_B, "include_tip": False, "include_numbers": False},
                  y_axis_config={"stroke_opacity": 0, "include_ticks": False}).move_to([4.2, -1.4, 0])
        c = ax.plot(lambda x: t_pdf(x, 36), x_range=[-3.5, 3.5], color=CHALK, stroke_width=3)
        tails = VGroup(ax.get_area(c, x_range=[2.09, 3.5], color=C3, opacity=0.8), ax.get_area(c, x_range=[-3.5, -2.09], color=C3, opacity=0.8))
        pv = T("p-value ≈ 0.04 (two-sided)", SMALL, C3).next_to(ax, DOWN, buff=0.15)
        self.play(Create(ax), Create(c), run_time=0.8)
        self.play(FadeIn(tails), Write(pv))
        self.caption("0.04 < 0.05: convincing evidence the mean heights differ.", color=HI, wait=2)
        self.ending("Two separate groups? Two-sample t. Same subjects twice? Paired t.")
