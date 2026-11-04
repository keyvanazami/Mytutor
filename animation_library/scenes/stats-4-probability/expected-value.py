import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "expected-value",
    "title": "Expected value of a discrete random variable",
    "courses": ["AP Statistics"],
    "unit": "Stats 4: Probability, random variables and probability distributions",
    "ced_topics": ["4.7", "4.8"],
    "concept": "The expected value (mean) of a discrete random variable is the probability-weighted average Σ x·P(x), the long-run average outcome and the balance point of its probability histogram",
    "description": "A spinner pays $10 with probability 0.2, $2 with 0.3 and $0 with 0.5: the probability histogram is drawn, each x·P(x) is computed and summed to E(X) = $2.60, a fulcrum balances the histogram at 2.6, and a $3 ticket loses 40 cents a play in the long run.",
    "tags": ["expected value", "mean of a random variable", "discrete random variable", "probability distribution", "probability histogram", "sum of x times P(x)", "long-run average", "fair game", "mu x"],
    "aliases": ["how to find expected value", "is the game fair", "average winnings"],
    "example": "spinner: $10 (0.2), $2 (0.3), $0 (0.5); costs $3",
}


class ExpectedValue(BoardScene):
    def construct(self):
        self.title("Expected value")
        ax, nums = board_axes((0, 11, 1), (0, 0.6, 0.1), x_len=6.6, y_len=3.8, x_label="$ won", y_label="P", size=18)
        VGroup(ax, nums).shift(LEFT * 3.2 + DOWN * 0.6)
        vals, probs = [0, 2, 10], [0.5, 0.3, 0.2]
        bars = VGroup(*[hist_bars(ax, [v - 0.4], [p], 0.8, color=C1)[0] for v, p in zip(vals, probs)])
        self.play(Create(ax), FadeIn(nums), run_time=0.8)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.2), run_time=1.2)
        self.caption("Win $0, $2 or $10 with these chances.", wait=1)

        lines = [T(f"{v} × {p} = {v * p:g}", SMALL) for v, p in zip(vals, probs)]
        total = T("E(X) = 0 + 0.6 + 2 = $2.60", MID, HI)
        panel = side_panel(T("x · P(x)", MID, C2), *lines, total, center_x=4.0, width=5.2)
        self.play(Write(panel[0]))
        for i in range(3):
            self.play(Write(panel[i + 1]), Indicate(bars[i], color=C2), run_time=0.8)
        self.play(Write(panel[4]))
        self.caption("Weight each value by its chance, then add.", wait=1.3)

        fulcrum = Triangle(color=HI, fill_opacity=1).scale(0.2).move_to(ax.c2p(2.6, 0) + DOWN * 0.45)
        self.play(FadeIn(fulcrum, shift=UP * 0.2))
        self.caption("$2.60 is the balance point of the histogram.", wait=1.5)
        cost = T("ticket $3: 2.60 − 3 = −$0.40", MID, C3)
        panel2 = side_panel(*[m.copy() for m in panel], cost, center_x=4.0, width=5.2)
        self.play(ReplacementTransform(panel, VGroup(*panel2[:5])), Write(cost))
        self.caption("Over many plays you lose about 40 cents each time.", color=HI, wait=2)
        self.ending("Expected value is a long-run average, not one play.")
