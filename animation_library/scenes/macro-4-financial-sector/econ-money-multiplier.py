import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-money-multiplier",
    "title": "Fractional reserve banking: T-accounts and the money multiplier",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 4: Financial Sector",
    "ced_topics": ["4.3", "4.4"],
    "concept": "A bank must keep the required reserve ratio of each deposit and can lend its excess reserves; each loan is redeposited and partly lent again, so the banking system can expand the money supply by up to excess reserves × the money multiplier, 1 ÷ reserve requirement",
    "description": "A 1,000 dollar cash deposit enters Bank A's T-account (reserves 1,000 | deposits 1,000); with a 10% reserve requirement the reserves split into 100 required and 900 excess, which become a 900 dollar loan; bars of new deposits 900, 810, 729, ... appear at the next banks, and the panel computes the money multiplier 1 ÷ 0.10 = 10 and the maximum new money 900 × 10 = 9,000 dollars.",
    "tags": ["money multiplier", "T-account", "balance sheet", "required reserves", "excess reserves", "reserve requirement", "fractional reserve banking", "money creation", "demand deposits", "maximum change in money supply"],
    "aliases": ["how do banks create money", "how to fill in a T-account", "maximum change in the money supply"],
    "example": "deposit 1,000 dollars, reserve requirement 10%: excess 900, multiplier 10, up to 9,000 new money",
}


class EconMoneyMultiplier(BoardScene):
    def construct(self):
        self.title("Banks create money")
        top = Line([-6.4, 2.0, 0], [-1.0, 2.0, 0], color=CHALK, stroke_width=3)
        mid = Line([-3.7, 2.0, 0], [-3.7, 0.15, 0], color=CHALK, stroke_width=3)
        name = T("Bank A", SMALL, HI).next_to(top, UP, buff=0.1)
        ha = T("Assets", SMALL, C2).move_to([-5.05, 1.7, 0])
        hl = T("Liabilities", SMALL, C1).move_to([-2.35, 1.7, 0])
        self.play(Create(top), Create(mid), FadeIn(name), FadeIn(ha), FadeIn(hl))
        cash = T("$1,000 cash", SMALL, HI).move_to([-3.7, -1.4, 0])
        self.play(FadeIn(cash, shift=UP))
        dep = T("deposits 1,000", SMALL).move_to([-2.35, 1.1, 0])
        res = T("reserves 1,000", SMALL).move_to([-5.05, 1.1, 0])
        self.play(ReplacementTransform(cash.copy(), dep), ReplacementTransform(cash, res))
        self.caption("A $1,000 cash deposit: assets = liabilities.", wait=1.0)
        rr = T("required 100", SMALL, C3).move_to([-5.05, 1.1, 0])
        er = T("excess 900", SMALL, C2).move_to([-5.05, 0.5, 0])
        rule = side_panel(T("reserve requirement 10%", SMALL, C3), center_x=3.9, width=5.4)
        self.play(Write(rule))
        self.play(ReplacementTransform(res, VGroup(rr, er)))
        self.caption("Keep 10% as required reserves; 900 is excess.", color=C3, wait=1.0)
        loan = T("loans 900", SMALL, C2).move_to([-5.05, 0.5, 0])
        rr2 = T("reserves 100", SMALL, C3).move_to([-5.05, 1.1, 0])
        self.play(ReplacementTransform(er, loan), ReplacementTransform(rr, rr2))
        self.caption("The bank lends its excess reserves.", color=C2, wait=0.8)

        ax, _ = board_axes((0, 8, 1), (0, 1000, 200), x_len=5.2, y_len=2.1, numbers=False, x_label="", y_label="")
        ax.move_to([-3.3, -1.75, 0])
        vals = [900 * 0.9 ** k for k in range(7)]
        bars = VGroup(*[hist_bars(ax, [k + 0.6], [v], 0.7, color=C2, opacity=0.8)[0] for k, v in enumerate(vals)])
        bl = T("deposits at the next banks: 900, 810, 729...", 22, C2).next_to(ax, UP, buff=0.05)
        self.play(Create(ax), FadeIn(bl), LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.25), run_time=2.2)
        self.caption("Each loan is redeposited and 90% of it lent again.", wait=1.0)
        p = side_panel(T("reserve requirement 10%", SMALL, C3), T("money multiplier", SMALL), T("= 1 ÷ 0.10 = 10", MID, HI),
                       T("max new money", SMALL), T("= 900 × 10 = $9,000", MID, HI), center_x=3.9, width=5.4)
        self.play(ReplacementTransform(rule, p[0]), Write(p[1:3]))
        self.play(Write(p[3:]))
        self.caption("Excess reserves × multiplier = most money created.", color=HI, wait=1.6)
        self.ending("Find the excess reserves first in your problem.")
