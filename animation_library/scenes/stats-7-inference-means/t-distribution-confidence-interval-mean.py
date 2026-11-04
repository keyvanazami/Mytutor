import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "t-distribution-confidence-interval-mean",
    "title": "The t distribution and a confidence interval for a mean",
    "courses": ["AP Statistics"],
    "unit": "Stats 7: Inference for quantitative data: means",
    "ced_topics": ["7.2", "7.3"],
    "concept": "When σ is unknown we use s and the t distribution, which has heavier tails than the normal and approaches it as degrees of freedom n − 1 grow; the interval is x̄ ± t*·s/√n",
    "description": "t curves with 2, 5 and 30 degrees of freedom grow toward the normal curve with lighter tails; then 16 students' sleep (x̄ = 7.2 h, s = 1.2) gives SE 0.3, t* = 2.131 with df 15, margin 0.64 and the interval 6.56 to 7.84 hours.",
    "tags": ["t distribution", "degrees of freedom", "t star", "one-sample t-interval", "confidence interval for a mean", "standard error of the mean", "s over root n", "sigma unknown", "heavier tails"],
    "aliases": ["why use t instead of z", "how to find t star", "confidence interval for mu"],
    "example": "n = 16, x̄ = 7.2 hours, s = 1.2, 95%",
}


class TDistributionConfidenceIntervalMean(BoardScene):
    def construct(self):
        self.title("The t distribution")
        ax = Axes(x_range=[-4, 4, 1], y_range=[0, 0.45, 0.1], x_length=10, y_length=3.4,
                  axis_config={"color": GREY_B, "include_tip": False, "include_numbers": False},
                  y_axis_config={"stroke_opacity": 0, "include_ticks": False}).move_to([0, -0.6, 0])
        norm = ax.plot(normal_pdf, x_range=[-4, 4], color=GREY_A, stroke_width=3)
        nlab = T("normal", SMALL, GREY_A).move_to(ax.c2p(2.6, 0.38))
        self.play(Create(ax), Create(norm), Write(nlab), run_time=1.2)
        cur, lab = None, None
        for df, col in ((2, C3), (5, HI), (30, C2)):
            c = ax.plot(lambda x: t_pdf(x, df), x_range=[-4, 4], color=col, stroke_width=4)
            l = T(f"t, df = {df}", MID, col).move_to(ax.c2p(-2.8, 0.38))
            if cur is None:
                self.play(Create(c), Write(l))
            else:
                self.play(ReplacementTransform(cur, c), ReplacementTransform(lab, l), run_time=1.2)
            cur, lab = c, l
            self.caption({2: "Few data: heavier tails, since s is a rough guess for σ.",
                          5: "More data: closer to normal.",
                          30: "df = 30: almost the normal curve."}[df], wait=1.4)
        self.clear_board()

        f = row(T("x̄ ± t*", MID), frac("s", "√n", MID)).move_to([0, 2.2, 0])
        steps = side_panel(T("n = 16 students, x̄ = 7.2 h, s = 1.2 h", SMALL),
                           T("SE = 1.2 / √16 = 0.3", SMALL), T("df = 15 → t* = 2.131 (95%)", SMALL, C2),
                           T("ME = 2.131 × 0.3 ≈ 0.64", SMALL, C2), T("7.2 ± 0.64 → (6.56, 7.84) hours", MID, HI),
                           center_x=0, width=9, top=1.4, buff=0.25)
        self.play(Write(f))
        for s in steps:
            self.play(Write(s), run_time=0.8)
        self.caption("95% confident the mean sleep is 6.56 to 7.84 hours.", color=HI, wait=2)
        self.ending("Use df = n − 1 to find t*.")
