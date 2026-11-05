import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-monopoly-mr-dwl",
    "title": "Monopoly: MR below demand, MR = MC, price from demand, deadweight loss",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 4: Imperfect Competition",
    "ced_topics": ["4.1", "4.2"],
    "concept": "A monopolist must lower the price on every unit to sell one more, so marginal revenue lies below demand; it produces where MR = MC, charges the price on the demand curve above that quantity, and makes less output at a higher price than a competitive market, creating deadweight loss",
    "description": "Demand P = 10 − Q is drawn and MR = 10 − 2Q falls twice as fast (cutting price from 7 to 6 dollars raises sales from 3 to 4 but revenue only from 21 to 24, MR = 3); with MC = ATC = 2 dollars, MR = MC at Q = 4, a dashed line climbs to the demand curve for P = 6 dollars, the profit rectangle (6 − 2) × 4 = 16 fills, and the triangle out to the competitive Q = 8 is shaded as deadweight loss.",
    "tags": ["monopoly", "marginal revenue below demand", "MR = MC", "monopoly price", "deadweight loss of monopoly", "price maker", "monopoly profit", "allocative inefficiency", "P > MC", "barriers to entry"],
    "aliases": ["why is MR below demand for a monopoly", "how does a monopoly pick price and quantity", "where is the deadweight loss of monopoly"],
    "example": "D: P = 10 − Q, MR = 10 − 2Q, MC = ATC = 2 dollars: Q = 4, P = 6, profit 16, DWL 8",
}


class EconMonopolyMrDwl(BoardScene):
    def construct(self):
        self.title("Monopoly: MR = MC")
        ax, labs = econ_axes()
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        d = line_on(ax, (0, 10), (9.4, 0.6), C1, "D")
        self.play(Create(d))
        p = side_panel(T("Price 7: sell 3, TR = 21", SMALL), T("Price 6: sell 4, TR = 24", SMALL),
                       T("4th unit adds only $3", SMALL, C3), center_x=4.1, width=5.0)
        d7, d6 = Dot(ax.c2p(3, 7), color=CHALK, radius=0.09), Dot(ax.c2p(4, 6), color=CHALK, radius=0.09)
        self.play(FadeIn(d7), Write(p[0]))
        self.play(FadeIn(d6), Write(p[1]))
        self.play(Write(p[2]))
        self.caption("To sell one more, it cuts the price on every unit.", wait=1.0)
        mr = line_on(ax, (0, 10), (4.7, 0.6), C3, "MR")
        self.play(Create(mr), FadeOut(d7), FadeOut(d6))
        self.caption("So marginal revenue falls below demand.", color=C3, wait=0.8)

        mc = line_on(ax, (0, 2), (9.5, 2), C2, "MC = ATC")
        self.play(Create(mc), FadeOut(p))
        e = Dot(ax.c2p(4, 2), color=HI, radius=0.1)
        up = DashedLine(ax.c2p(4, 0), ax.c2p(4, 6), color=HI, stroke_width=3)
        top = Dot(ax.c2p(4, 6), color=HI, radius=0.1)
        pg = DashedLine(ax.c2p(4, 6), ax.c2p(0, 6), color=HI, stroke_width=3)
        pm = T("$6", 22, HI).next_to(ax.c2p(0, 6), LEFT, buff=0.1)
        qm = T("4", 22, HI).next_to(ax.c2p(4, 0), DOWN, buff=0.1)
        self.play(FadeIn(e, scale=2), FadeIn(qm))
        self.caption("Quantity where MR = MC: 4 units.", wait=0.6)
        self.play(Create(up), FadeIn(top), Create(pg), FadeIn(pm), run_time=1.2)
        self.caption("Price: go up to the demand curve, $6.", color=HI, wait=1.0)
        prof = Polygon(ax.c2p(0, 6), ax.c2p(4, 6), ax.c2p(4, 2), ax.c2p(0, 2), stroke_width=0, fill_color=C2, fill_opacity=0.4)
        dwl = Polygon(ax.c2p(4, 6), ax.c2p(4, 2), ax.c2p(8, 2), stroke_width=0, fill_color=C4, fill_opacity=0.6)
        qc = T("8", 22, C4).next_to(ax.c2p(8, 0), DOWN, buff=0.1)
        p2 = side_panel(T("profit = (6 − 2) × 4 = $16", SMALL, C2), T("competitive: P = MC, Q = 8", SMALL, C4),
                        T("DWL = ½ × 4 × 4 = $8", SMALL, C4), center_x=4.1, width=5.0)
        self.play(FadeIn(prof), Write(p2[0]))
        self.play(FadeIn(dwl), FadeIn(qc), Write(p2[1:]))
        self.caption("Less output, higher price: deadweight loss.", color=C4, wait=1.6)
        self.ending("Find MR = MC first, then read price off demand.")
