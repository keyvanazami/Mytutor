import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "binomial-distribution",
    "title": "The binomial distribution",
    "courses": ["AP Statistics"],
    "unit": "Stats 4: Probability, random variables and probability distributions",
    "ced_topics": ["4.10", "4.11"],
    "concept": "A binomial count X has a fixed number n of independent trials with the same success probability p; P(X = k) = (n choose k) p^k (1 − p)^(n − k), with mean np and SD √(np(1 − p))",
    "description": "Five free throws at 70%: the BINS conditions are checked, one order of 3 makes and 2 misses gets 0.7³·0.3², there are 10 such orders so P(X = 3) = 0.309, the full histogram for k = 0 to 5 is drawn, and the mean np = 3.5 and SD 1.02 are marked.",
    "tags": ["binomial distribution", "binomial probability", "BINS", "n choose k", "combinations", "binompdf", "binomcdf", "number of successes", "mean np", "standard deviation of binomial", "independent trials"],
    "aliases": ["binomial formula", "probability of exactly k successes", "is it binomial"],
    "example": "5 free throws, p = 0.7, P(X = 3)",
}


class BinomialDistribution(BoardScene):
    def construct(self):
        self.title("The binomial distribution")
        bins = side_panel(T("B: binary (make / miss)", SMALL), T("I: independent shots", SMALL), T("N: fixed n = 5", SMALL),
                          T("S: same p = 0.7", SMALL), center_x=-3.4, width=6, top=2.6)
        self.play(LaggedStart(*[Write(b) for b in bins], lag_ratio=0.3), run_time=2)
        self.caption("Five free throws at 70%: check BINS.", wait=1)

        seq = row(*[T(c, MID, C2 if c == "✓" else C3) for c in "✓✓✓✗✗"], buff=0.3)
        seq.move_to([3.6, 2.2, 0])
        one = T("0.7 × 0.7 × 0.7 × 0.3 × 0.3 = 0.0309", SMALL).next_to(seq, DOWN, buff=0.25)
        self.play(Write(seq), Write(one))
        self.caption("One order of 3 makes and 2 misses...", wait=1)
        ways = T("orders: 5 choose 3 = 10", SMALL, HI).next_to(one, DOWN, buff=0.25)
        p3 = T("P(X = 3) = 10 × 0.0309 = 0.309", MID, HI).next_to(ways, DOWN, buff=0.25)
        for m in (one, ways, p3):
            if m.get_right()[0] > 6.9:
                m.shift(LEFT * (m.get_right()[0] - 6.9))
        self.play(Write(ways))
        self.play(Write(p3))
        self.caption("...times the number of orders.", wait=1.3)
        self.play(FadeOut(bins), FadeOut(seq), FadeOut(one), FadeOut(ways), p3.animate.move_to([3.6, 2.4, 0]))

        from math import comb
        ps = [comb(5, k) * 0.7 ** k * 0.3 ** (5 - k) for k in range(6)]
        ax, nums = board_axes((0, 6, 1), (0, 0.4, 0.1), x_len=6.4, y_len=3.6, x_label="makes", y_label="P", size=18)
        VGroup(ax, nums).shift(LEFT * 3.0 + DOWN * 0.6)
        bars = VGroup(*[hist_bars(ax, [k - 0.4], [p], 0.8, color=HI if k == 3 else C1)[0] for k, p in enumerate(ps) if p > 0.001])
        self.play(Create(ax), FadeIn(nums), run_time=0.8)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.15), run_time=1.5)
        stats = side_panel(T("mean = np = 3.5", MID, C2), T("SD = √(5 · 0.7 · 0.3) ≈ 1.02", SMALL, C2), center_x=3.8, width=5.4, top=1.4)
        mean = Triangle(color=C2, fill_opacity=1).scale(0.15).move_to(ax.c2p(3.5, 0) + DOWN * 0.42)
        self.play(Write(stats), FadeIn(mean))
        self.caption("Skewed left because p > 0.5; centered at np.", color=HI, wait=2)
        self.ending("Exactly k? binompdf. At most k? binomcdf.")
