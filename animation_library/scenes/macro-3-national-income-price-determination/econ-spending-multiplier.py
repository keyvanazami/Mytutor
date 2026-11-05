import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-spending-multiplier",
    "title": "The spending multiplier: rounds of re-spending",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 3: National Income and Price Determination",
    "ced_topics": ["3.2", "3.8"],
    "concept": "An initial change in spending becomes someone's income, a fraction MPC of which is spent again, and so on; the rounds add up to the initial change times the spending multiplier 1 ÷ (1 − MPC) = 1 ÷ MPS, while the tax multiplier is −MPC ÷ MPS",
    "description": "The government spends 100 dollars more with MPC = 0.8: bars for each round of spending (100, 80, 64, 51.2, 41, ...) shrink by 0.8 each time and slide into a running-total bar that climbs toward 500; then the multiplier 1 ÷ (1 − 0.8) = 5 is shown, and a 100 dollar tax cut, whose first round is only 80, gives 4 × 100 = 400.",
    "tags": ["spending multiplier", "expenditure multiplier", "MPC", "MPS", "marginal propensity to consume", "tax multiplier", "1 / MPS", "change in real GDP", "fiscal policy multiplier", "rounds of spending"],
    "aliases": ["how does the multiplier work", "how to calculate the spending multiplier", "why is the tax multiplier smaller"],
    "example": "ΔG = 100 dollars, MPC = 0.8: multiplier 5, ΔGDP = 500; tax cut 100 → 400",
}


class EconSpendingMultiplier(BoardScene):
    def construct(self):
        self.title("The spending multiplier")
        ax, nums = board_axes((0, 9, 1), (0, 500, 100), x_len=7.0, y_len=4.6, numbers=False, x_label="", y_label="")
        ax.move_to([-2.8, -0.2, 0])
        yn = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(0, v), LEFT, buff=0.1) for v in range(100, 501, 100)])
        self.play(Create(ax), FadeIn(yn), run_time=0.8)
        top = DashedLine(ax.c2p(0, 500), ax.c2p(8.8, 500), color=HI, stroke_width=2)
        rounds = [100 * 0.8 ** k for k in range(7)]
        bars = VGroup(*[hist_bars(ax, [k + 0.6], [v], 0.6, color=C1, opacity=0.8)[0] for k, v in enumerate(rounds)])
        labs = VGroup(*[T(f"{v:.0f}", 20, C1).next_to(b, UP, buff=0.05) for v, b in zip(rounds, bars)])
        p = side_panel(T("G rises by $100", SMALL), T("MPC = 0.8", SMALL, C1), center_x=4.6, width=4.0)
        self.play(Write(p))
        self.play(GrowFromEdge(bars[0], DOWN), FadeIn(labs[0]))
        self.caption("$100 of spending becomes someone's income...", wait=0.6)
        self.play(GrowFromEdge(bars[1], DOWN), FadeIn(labs[1]))
        self.caption("...who spends 80% of it: $80, then $64...", color=C1, wait=0.4)
        self.play(LaggedStart(*[AnimationGroup(GrowFromEdge(b, DOWN), FadeIn(l)) for b, l in zip(bars[2:], labs[2:])], lag_ratio=0.3), run_time=1.6)
        self.caption("Each round is 0.8 times the one before.", wait=0.6)
        tb = hist_bars(ax, [7.8], [500], 0.8, color=HI, opacity=0.3)[0].set_stroke(HI, 2)
        tot_t = T("total → 500", 22, HI).next_to(tb, UP, buff=0.05)
        stacked, y = VGroup(), 0
        for v in rounds:
            p0, p1 = ax.c2p(7.8, y), ax.c2p(8.6, y + v)
            stacked.add(Rectangle(width=p1[0] - p0[0], height=p1[1] - p0[1], stroke_color=BOARD, stroke_width=2,
                                  fill_color=C1, fill_opacity=0.8).move_to((p0 + p1) / 2))
            y += v
        self.play(FadeIn(tb), Create(top), FadeIn(tot_t))
        self.play(*[TransformFromCopy(bars[k], stacked[k]) for k in range(7)], run_time=2)
        self.caption("The rounds keep adding up, toward $500.", color=HI, wait=0.8)
        p2 = side_panel(T("G rises by $100", SMALL), T("MPC = 0.8", SMALL, C1), T("multiplier = 1 ÷ (1 − 0.8) = 5", SMALL, HI),
                        T("ΔGDP = 5 × 100 = $500", SMALL, HI), T("tax cut $100: first round 80", SMALL, C3),
                        T("tax multiplier 4 → $400", SMALL, C3), center_x=4.6, width=4.0)
        self.play(ReplacementTransform(p, VGroup(*p2[:2])), Write(p2[2:4]))
        self.caption("Spending multiplier = 1 ÷ MPS.", color=HI, wait=1.0)
        self.play(Write(p2[4:]))
        self.caption("A tax cut is partly saved first, so it moves GDP less.", color=C3, wait=1.6)
        self.ending("What is the MPC in your problem?")
