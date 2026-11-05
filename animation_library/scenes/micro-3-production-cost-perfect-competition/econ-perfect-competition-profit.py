import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-perfect-competition-profit",
    "title": "Perfectly competitive firm: MR = MC, profit, break-even and shutdown",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 3: Production, Cost, and the Perfect Competition Model",
    "ced_topics": ["3.4", "3.5", "3.6", "3.7"],
    "concept": "A price-taking firm faces a horizontal demand curve P = MR, produces where MR = MC, and earns profit (P − ATC) × q; if the price falls to the minimum of ATC it breaks even, and below the minimum of AVC it shuts down in the short run",
    "description": "With MC, ATC and AVC drawn, the price line at 30 dollars (P = MR = D) meets MC at q = 5; dashed guides drop to the ATC of 16.40 dollars and the profit rectangle (30 − 16.40) × 5 = 68 dollars fills; then the price line slides down to 15 dollars (minimum ATC, zero economic profit) and to 6 dollars (minimum AVC, the shutdown point).",
    "tags": ["perfect competition", "price taker", "MR = MC", "profit maximization", "profit rectangle", "economic profit", "break-even point", "shutdown point", "P = MR = D = AR", "short-run loss"],
    "aliases": ["how to find profit on a perfect competition graph", "when should a firm shut down", "where is the break-even price"],
    "example": "P = 30 dollars, q = 5, ATC = 16.40 dollars, profit 68 dollars; break-even 15, shutdown 6",
}

AVC = lambda q: q * q - 6 * q + 15
ATC = lambda q: AVC(q) + 32 / q
MC = lambda q: 3 * q * q - 12 * q + 15


class EconPerfectCompetitionProfit(BoardScene):
    def construct(self):
        self.title("Competitive firm: MR = MC")
        ax, labs = econ_axes("Output (q)", "Price, cost")
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        P = lambda q, v: ax.c2p(1.6 * q, v / 4)

        def curve(fn, lo, hi, col):
            return ax.plot(lambda x: fn(x / 1.6) / 4, x_range=[lo * 1.6, hi * 1.6], color=col, stroke_width=4)
        mc, avc, atc = curve(MC, 0.4, 5.5, C3), curve(AVC, 0.4, 6.0, C2), curve(ATC, 1.75, 6.0, C1)
        lab = VGroup(T("MC", 24, C3).next_to(mc.get_end(), UP, buff=0.05), T("AVC", 24, C2).next_to(avc.get_end(), RIGHT, buff=0.1),
                     T("ATC", 24, C1).next_to(atc.get_end(), RIGHT, buff=0.1))
        self.play(Create(mc), Create(avc), Create(atc), FadeIn(lab), run_time=1.5)
        pl = Line(P(0, 30), P(6.1, 30), color=HI, stroke_width=4)
        pll = T("P = MR = D", 22, HI).next_to(P(6.1, 30), RIGHT, buff=0.1)
        pnum = T("$30", 22, HI).next_to(P(0, 30), LEFT, buff=0.1)
        self.play(Create(pl), Write(pll), FadeIn(pnum))
        self.caption("A price taker sells every unit at the market price.", color=HI, wait=1.0)
        e = Dot(P(5, 30), color=CHALK, radius=0.1)
        gq = DashedLine(P(5, 30), P(5, 0), color=GREY_A, stroke_width=2)
        ql = T("q = 5", 22).next_to(P(5, 0), UL, buff=0.1)
        self.play(FadeIn(e, scale=2), Create(gq), FadeIn(ql))
        self.caption("Produce where MR = MC.", wait=0.8)
        atc5 = ATC(5)
        prof = Polygon(P(0, 30), P(5, 30), P(5, atc5), P(0, atc5), stroke_width=0, fill_color=C2, fill_opacity=0.45)
        an = T("$16.40", 20, C1).next_to(P(0, atc5), LEFT, buff=0.1)
        p = side_panel(T("profit = (P − ATC) × q", SMALL), T("= (30 − 16.40) × 5", SMALL), T("= $68", MID, C2),
                       center_x=4.6, width=4.0, top=2.4)
        self.play(FadeIn(prof), FadeIn(an), Write(p))
        self.caption("Profit: the rectangle between price and ATC.", color=C2, wait=1.3)

        self.play(FadeOut(prof), FadeOut(an), FadeOut(e), FadeOut(gq), FadeOut(ql), FadeOut(p), FadeOut(pnum))
        be = Dot(P(4, 15), color=CHALK, radius=0.11)
        p2 = side_panel(T("P = min ATC ($15):", SMALL, C1), T("break even, zero profit", SMALL, C1), center_x=4.6, width=4.0, top=2.4)
        self.play(pl.animate.shift(P(0, 15) - P(0, 30)), FadeOut(pll), run_time=1.5)
        self.play(FadeIn(be, scale=2), Write(p2))
        self.caption("At the bottom of ATC the firm only breaks even.", color=C1, wait=1.2)
        sd = Dot(P(3, 6), color=CHALK, radius=0.11)
        p3 = side_panel(*[m.copy() for m in p2], T("P < min AVC ($6):", SMALL, C2), T("shut down", SMALL, C2), center_x=4.6, width=4.0, top=2.4)
        self.play(pl.animate.shift(P(0, 6) - P(0, 15)), run_time=1.5)
        self.play(FadeIn(sd, scale=2), Write(p3[2:]))
        self.caption("Below min AVC it can't cover variable cost: shut down.", color=C2, wait=1.6)
        self.ending("Compare the price with ATC and AVC at MR = MC.")
