import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "inference-for-slope",
    "title": "Inference for the slope of a regression line",
    "courses": ["AP Statistics"],
    "unit": "Stats 9: Inference for quantitative data: slopes",
    "ced_topics": ["9.2", "9.3", "9.4", "9.5"],
    "concept": "The sample slope b varies from sample to sample around the true slope β; t = (b − 0)/SE_b tests H0: β = 0 with df = n − 2, and b ± t*·SE_b is a confidence interval for β",
    "description": "Several random samples from the same population each give a slightly different least-squares line, showing slopes vary; then a sample of 20 with b = 2.4 and SE_b = 0.8 gives t = 3.0 (df 18, p ≈ 0.008) and a 95% interval 0.72 to 4.08 that does not include 0.",
    "tags": ["inference for slope", "slope of regression", "t test for slope", "confidence interval for slope", "standard error of the slope", "SE b", "beta", "df = n − 2", "LINER conditions", "regression output"],
    "aliases": ["is there a linear relationship", "test the slope", "computer regression output"],
    "example": "n = 20, b = 2.4, SE_b = 0.8",
}


class InferenceForSlope(BoardScene):
    def construct(self):
        self.title("Inference for the slope")
        ax, nums = board_axes((0, 10, 2), (0, 30, 10), x_len=6.0, y_len=4.4)
        VGroup(ax, nums).shift(LEFT * 3.2 + DOWN * 0.4)
        self.play(Create(ax), FadeIn(nums), run_time=0.8)
        rng = np.random.default_rng(9)
        beta = 2.0
        truth = ax.plot(lambda x: 5 + beta * x, x_range=[0, 10], color=HI, stroke_width=3)
        tl = T("true line, slope β", SMALL, HI).move_to(ax.c2p(2.6, 27))
        self.play(Create(truth), Write(tl))
        dots = lines = None
        slopes = []
        for k in range(4):
            xs = rng.uniform(0.5, 9.5, 20)
            ys = 5 + beta * xs + rng.normal(0, 3, 20)
            b, a = np.polyfit(xs, ys, 1)
            slopes.append(b)
            nd = VGroup(*[Dot(ax.c2p(x, min(max(y, 0), 30)), radius=0.05, color=C1) for x, y in zip(xs, ys)])
            nl = ax.plot(lambda x: a + b * x, x_range=[0, 10], color=C2, stroke_width=3)
            lab = side_panel(*[T(f"sample {i + 1}: b = {s:.2f}", SMALL, C2) for i, s in enumerate(slopes)], center_x=4.0, width=5)
            if dots is None:
                self.play(FadeIn(nd), Create(nl), Write(lab), run_time=1)
            else:
                self.play(Transform(dots, nd), Transform(lines, nl), ReplacementTransform(panel, lab), run_time=1)
            dots = dots or nd
            lines = lines or nl
            panel = lab
            self.wait(0.6)
        self.caption("Each sample's slope b wobbles around the true β.", wait=1.5)
        self.clear_board()

        steps = side_panel(T("H0: β = 0 (no linear relationship)", SMALL), T("n = 20, b = 2.4, SE_b = 0.8", SMALL),
                           row(T("t =", SMALL), frac("2.4 − 0", "0.8", SMALL), T("= 3.0,  df = n − 2 = 18", SMALL)),
                           T("p-value ≈ 0.008 → reject H0", SMALL, C3),
                           T("95% CI: 2.4 ± 2.101 × 0.8 = (0.72, 4.08)", SMALL, HI),
                           center_x=0, width=10, top=2.4, buff=0.3)
        for s in steps:
            self.play(Write(s), run_time=0.9)
        self.caption("0 is not in the interval: evidence of a real positive slope.", color=HI, wait=2)
        self.ending("Read b and SE_b from the computer output, then use df = n − 2.")
