import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "significance-test-p-value",
    "title": "Significance tests and p-values for a proportion",
    "courses": ["AP Statistics"],
    "unit": "Stats 6: Inference for categorical data: proportions",
    "ced_topics": ["6.4", "6.5", "6.6"],
    "concept": "A test assumes H0 is true, measures how far the sample is from it with z = (p̂ − p0)/√(p0(1 − p0)/n), and the p-value is the probability of a result at least that extreme if H0 were true; a p-value below α is convincing evidence for Ha",
    "description": "Is a coin biased toward heads? H0: p = 0.5, Ha: p > 0.5, 59 heads in 100 flips: the null sampling distribution is drawn, p̂ = 0.59 sits at z = 1.8, the tail beyond is shaded as p-value 0.036, which is compared with α = 0.05 to reject H0 with a conclusion in context.",
    "tags": ["significance test", "hypothesis test", "null hypothesis", "alternative hypothesis", "p-value", "test statistic", "one-proportion z-test", "significance level", "alpha", "reject H0", "fail to reject", "statistically significant"],
    "aliases": ["what is a p-value", "how to do a hypothesis test", "reject or fail to reject"],
    "example": "59 heads in 100 flips, H0: p = 0.5, Ha: p > 0.5",
}


class SignificanceTestPValue(BoardScene):
    def construct(self):
        self.title("Significance tests and p-values")
        hyp = side_panel(T("H0: p = 0.5  (fair coin)", SMALL), T("Ha: p > 0.5  (favors heads)", SMALL), T("data: 59 heads in 100", SMALL, C1),
                         center_x=-3.2, width=6, top=2.6, buff=0.25)
        self.play(Write(hyp), run_time=1.8)
        self.caption("Suppose the coin is fair. How surprising is 59 heads?", wait=1.2)
        ax, labs = normal_axes(0.5, 0.05, x_len=10, y_len=2.6, size=20)
        VGroup(ax, labs).move_to([0, -1.6, 0])
        curve = bell(ax)
        self.play(Create(ax), FadeIn(labs), Create(curve), run_time=1.3)
        self.caption("Sampling distribution of p̂ if H0 is true: SD = √(0.5·0.5/100) = 0.05.", wait=1.5)
        z = 1.8
        pin = Line(ax.c2p(z, 0), ax.c2p(z, normal_pdf(z) + 0.2), color=C3, stroke_width=4)
        pl = T("p̂ = 0.59", SMALL, C3).next_to(pin, UP, buff=0.05)
        zt = row(T("z =", SMALL), frac("0.59 − 0.5", "0.05", SMALL), T("= 1.8", SMALL, C3)).move_to([3.6, 1.9, 0])
        self.play(Create(pin), Write(pl), Write(zt))
        self.caption("1.8 SDs above what H0 predicts.", wait=1.2)
        tail = ax.get_area(curve, x_range=[z, 3.8], color=C3, opacity=0.8)
        pv = T("p-value = P(z ≥ 1.8) ≈ 0.036", MID, C3).next_to(zt, DOWN, buff=0.3)
        if pv.get_right()[0] > 6.9:
            pv.shift(LEFT * (pv.get_right()[0] - 6.9))
        self.play(FadeIn(tail), Write(pv))
        self.caption("If the coin were fair, 59+ heads happens only 3.6% of the time.", wait=1.8)
        dec = T("0.036 < α = 0.05 → reject H0", MID, HI).next_to(pv, DOWN, buff=0.25)
        if dec.get_right()[0] > 6.9:
            dec.shift(LEFT * (dec.get_right()[0] - 6.9))
        self.play(Write(dec))
        self.caption("Convincing evidence the coin favors heads.", color=HI, wait=2)
        self.ending("Small p-value: the data are hard to explain by chance alone.")
