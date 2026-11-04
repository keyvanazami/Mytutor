import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "sampling-distribution-proportion",
    "title": "The sampling distribution of a sample proportion",
    "courses": ["AP Statistics"],
    "unit": "Stats 5: Sampling distributions",
    "ced_topics": ["5.4", "5.5"],
    "concept": "Sample proportions p̂ vary from sample to sample; their distribution is centered at p (unbiased) with SD √(p(1 − p)/n), and is approximately normal when np ≥ 10 and n(1 − p) ≥ 10",
    "description": "A population where 60% like a new lunch menu: samples of 50 are drawn one at a time and their p̂ values stack into a dot plot centered at 0.60; the SD √(0.6·0.4/50) ≈ 0.069 is marked, the large counts check (30 and 20) is done, and a normal curve is laid over it.",
    "tags": ["sampling distribution of p-hat", "sample proportion", "p-hat", "standard deviation of p-hat", "large counts condition", "10% condition", "unbiased estimator", "sampling variability", "normal approximation"],
    "aliases": ["distribution of sample proportions", "how much does p hat vary", "np at least 10"],
    "example": "p = 0.6, samples of n = 50",
}


class SamplingDistributionProportion(BoardScene):
    def construct(self):
        self.title("Sampling distribution of p̂")
        rng = np.random.default_rng(4)
        nl, nums = number_line(0.4, 0.8, 0.05, length=9, label_every=2)
        VGroup(nl, nums).move_to([-2.2, -2.4, 0])
        plab = T("p̂", SMALL, GREY_A).next_to(nl, RIGHT, buff=0.2)
        self.play(Create(nl), FadeIn(nums), Write(plab))
        self.caption("60% of all students like the new menu. Survey 50 at random.", wait=1.2)
        phats = np.clip(np.round(rng.binomial(50, 0.6, 120) / 50, 2), 0.4, 0.8)
        seen = {}
        dots = VGroup()
        for v in phats:
            k = seen.get(v, 0)
            seen[v] = k + 1
            dots.add(Dot(nl.n2p(v) + UP * (0.2 + k * 0.16), radius=0.07, color=C1))
        first = VGroup(*dots[:4])
        for i, d in enumerate(first):
            t = T(f"sample {i + 1}: p̂ = {phats[i]:.2f}", SMALL, C1).move_to([3.6, 2.2 - i * 0.45, 0])
            self.play(FadeIn(d, scale=2), Write(t), run_time=0.6)
        self.caption("Each sample gives a different p̂.", wait=1)
        self.play(LaggedStart(*[FadeIn(d) for d in dots[4:]], lag_ratio=0.02), run_time=2.5)
        cen = DashedLine(nl.n2p(0.6), nl.n2p(0.6) + UP * 3.2, color=HI, stroke_width=3)
        self.play(Create(cen))
        self.caption("Centered at p = 0.6: p̂ is unbiased.", wait=1.3)
        self.play(*[FadeOut(m) for m in self.mobjects if isinstance(m, Text) and m.get_center()[0] > 1.5 and m.get_center()[1] > 0])
        facts = side_panel(T("SD = √(0.6 · 0.4 / 50) ≈ 0.069", SMALL, C2),
                           T("np = 30 ≥ 10, n(1 − p) = 20 ≥ 10", SMALL, C2),
                           T("→ approximately normal", SMALL, HI), center_x=3.9, width=5.6, top=2.6)
        self.play(Write(facts), run_time=2)
        sd_band = DoubleArrow(nl.n2p(0.462) + UP * 3.0, nl.n2p(0.738) + UP * 3.0, color=C2, buff=0, tip_length=0.15, stroke_width=3)
        self.play(GrowFromCenter(sd_band))
        self.caption("Most samples land within about 2 SDs: 0.46 to 0.74.", color=HI, wait=2)
        self.ending("Center p, spread √(p(1 − p)/n), check large counts.")
