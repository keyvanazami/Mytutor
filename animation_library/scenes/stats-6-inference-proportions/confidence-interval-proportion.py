import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "confidence-interval-proportion",
    "title": "Confidence intervals for a proportion and what 95% confident means",
    "courses": ["AP Statistics"],
    "unit": "Stats 6: Inference for categorical data: proportions",
    "ced_topics": ["6.2", "6.3"],
    "concept": "A confidence interval is estimate ± margin of error, p̂ ± z*√(p̂(1 − p̂)/n); 95% confidence means that about 95% of intervals made this way capture the true p, not that p has a 95% chance of being in this one",
    "description": "A poll of 200 finds p̂ = 0.62: the standard error 0.034 and z* = 1.96 build the margin of error 0.067 and the interval 0.553 to 0.687; then 20 intervals from repeated samples are stacked against the true p and 19 of them capture it.",
    "tags": ["confidence interval", "one-proportion z-interval", "margin of error", "standard error", "critical value", "z star", "confidence level", "interpret a confidence interval", "95% confident", "point estimate"],
    "aliases": ["what does 95 percent confident mean", "how to build a confidence interval", "margin of error formula"],
    "example": "n = 200, p̂ = 0.62, 95% interval",
}


class ConfidenceIntervalProportion(BoardScene):
    def construct(self):
        self.title("Confidence interval for a proportion")
        f = row(T("p̂ ± z*", MID), T("√(p̂(1 − p̂)/n)", MID)).move_to([0, 2.5, 0])
        self.play(Write(f))
        self.caption("estimate ± margin of error", wait=1)
        steps = side_panel(T("p̂ = 124/200 = 0.62", SMALL), T("SE = √(0.62 · 0.38 / 200) ≈ 0.034", SMALL),
                           T("ME = 1.96 × 0.034 ≈ 0.067", SMALL, C2), T("0.62 ± 0.067 → (0.553, 0.687)", MID, HI),
                           center_x=0, width=9, top=1.9, buff=0.3)
        for s in steps:
            self.play(Write(s), run_time=0.9)
        self.caption("95% confident the true proportion is between 0.553 and 0.687.", wait=2)
        self.play(FadeOut(steps), FadeOut(f))

        nl, nums = number_line(0.5, 0.75, 0.05, length=9, size=20)
        VGroup(nl, nums).move_to([0, -2.6, 0])
        p_true = 0.6
        truth = DashedLine(nl.n2p(p_true), nl.n2p(p_true) + UP * 5.0, color=HI, stroke_width=3)
        tl = T("true p = 0.60", SMALL, HI).next_to(truth, UP, buff=0.05).shift(RIGHT * 1.3)
        self.play(Create(nl), FadeIn(nums), Create(truth), Write(tl))
        rng = np.random.default_rng(8)
        centers = np.clip(rng.normal(p_true, 0.0346, 20), 0.52, 0.73)
        for i, c in enumerate(centers):
            if abs(c - p_true) > 0.06:
                centers[i] = p_true + np.sign(c - p_true) * 0.055
        centers[13] = 0.685   # the one miss
        ints = VGroup()
        for i, c in enumerate(centers):
            y = -2.25 + i * 0.22
            hit = abs(c - p_true) <= 0.067
            col = C2 if hit else C3
            ints.add(VGroup(Line(nl.n2p(c - 0.067) + UP * (y + 2.6), nl.n2p(c + 0.067) + UP * (y + 2.6), color=col, stroke_width=4),
                            Dot(nl.n2p(c) + UP * (y + 2.6), radius=0.05, color=col)))
        self.caption("Repeat: every sample gives its own interval.", wait=0)
        self.play(LaggedStart(*[Create(i) for i in ints], lag_ratio=0.12), run_time=3)
        n_hit = sum(1 for c in centers if abs(c - p_true) <= 0.067)
        self.caption(f"{n_hit} of 20 catch the true p. That's what 95% confidence means.", color=HI, wait=2.2)
        self.ending("Interpret in context: 'we are 95% confident that...'")
