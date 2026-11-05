import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-money-market-monetary-policy",
    "title": "The money market and expansionary monetary policy",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 4: Financial Sector",
    "ced_topics": ["4.5", "4.6"],
    "concept": "In the money market the nominal interest rate is set where the downward-sloping money demand curve meets the vertical money supply curve chosen by the central bank; buying bonds (open market purchase) shifts money supply right and lowers the interest rate, which raises interest-sensitive spending (investment) and shifts AD right",
    "description": "Money demand MD slopes down and a vertical money supply MS₁ meets it at a nominal interest rate of 6%; the central bank buys bonds, MS shifts right to MS₂ and the equilibrium slides down MD to 4%; a chain of boxes then lights up: i ↓ → investment ↑ → AD ↑ → real GDP and price level ↑.",
    "tags": ["money market", "money supply", "money demand", "nominal interest rate", "open market operations", "buy bonds", "expansionary monetary policy", "Federal Reserve", "transmission mechanism", "interest rate and investment"],
    "aliases": ["what happens when the Fed buys bonds", "how to draw the money market graph", "how does monetary policy affect AD"],
    "example": "MS shifts right: nominal interest rate falls from 6% to 4%",
}


class EconMoneyMarketMonetaryPolicy(BoardScene):
    def construct(self):
        self.title("Money market and monetary policy")
        ax, labs = econ_axes("Quantity of money", "Nominal interest rate", x_len=5.6, y_len=4.0)
        VGroup(ax, labs).move_to([-3.4, 0.35, 0])
        labs[1].shift(RIGHT * (ax.get_left()[0] - 0.3 - labs[1].get_left()[0]))
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        md = line_on(ax, (1, 9), (9.3, 0.7), C1, "MD")
        ms = line_on(ax, (4, 0.3), (4, 9.6), C2, "MS₁")
        self.play(Create(md), Create(ms))
        e = Dot(ax.c2p(4, 6), color=HI, radius=0.1)
        g = DashedLine(ax.c2p(4, 6), ax.c2p(0, 6), color=GREY_A, stroke_width=2)
        i1 = T("6%", 22, HI).next_to(ax.c2p(0, 6), LEFT, buff=0.1)
        self.play(FadeIn(e), Create(g), FadeIn(i1))
        self.caption("The interest rate is set where MD meets MS.", wait=1.0)
        ms2 = line_on(ax, (6, 0.3), (6, 9.6), C2, "MS₂")
        ghost = ms.copy().set_opacity(0.3)
        self.add(ghost)
        self.caption("The Fed buys bonds: more money in banks.", color=C2, wait=0.3)
        self.play(ReplacementTransform(ms, ms2), run_time=1.5)
        e2 = Dot(ax.c2p(6, 4), color=HI, radius=0.1)
        g2 = DashedLine(ax.c2p(6, 4), ax.c2p(0, 4), color=GREY_A, stroke_width=2)
        i2 = T("4%", 22, HI).next_to(ax.c2p(0, 4), LEFT, buff=0.1)
        self.play(e.animate.set_opacity(0.3), FadeIn(e2), Create(g2), FadeIn(i2))
        self.caption("Money supply shifts right: the interest rate falls.", color=HI, wait=1.0)
        chain, boxes, arrows = flow("interest rate ↓", "investment ↑", "AD ↑", "real GDP ↑, PL ↑", size=SMALL,
                                    colors=[HI, C1, C2, C3], buff=0.35, direction=DOWN)
        chain.move_to([3.8, 0.55, 0])
        self.play(LaggedStart(*[FadeIn(b, shift=RIGHT * 0.2) for b in boxes], lag_ratio=0.3),
                  LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.3), run_time=2)
        self.caption("Cheaper borrowing: more investment, AD shifts right.", color=C2, wait=1.2)
        note = T("Selling bonds does the reverse.", SMALL, GREY_A).move_to([3.8, -2.2, 0])
        self.play(FadeIn(note))
        self.caption("Expansionary policy fights a recession.", wait=1.4)
        self.ending("Is the central bank in your problem buying or selling bonds?")
