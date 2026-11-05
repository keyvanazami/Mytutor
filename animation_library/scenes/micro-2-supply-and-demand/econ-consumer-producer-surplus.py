import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-consumer-producer-surplus",
    "title": "Consumer surplus and producer surplus",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 2: Supply and Demand",
    "ced_topics": ["2.6"],
    "concept": "Consumer surplus is the area below demand and above the price (willingness to pay minus price paid); producer surplus is the area above supply and below the price; at the competitive equilibrium their sum, total surplus, is as large as possible",
    "description": "Demand from 9 dollars and supply from 1 dollar cross at P = 5, Q = 4: one buyer willing to pay 8 dollars who pays 5 gets 3 dollars of surplus (a bracket), then the consumer surplus triangle above the price fills in (½ × 4 × 4 = 8) and the producer surplus triangle below it (½ × 4 × 4 = 8), total surplus 16.",
    "tags": ["consumer surplus", "producer surplus", "total surplus", "willingness to pay", "area of triangle", "economic surplus", "allocative efficiency", "market equilibrium", "CS and PS", "welfare"],
    "aliases": ["how to calculate consumer surplus", "where is producer surplus on the graph", "what is total surplus"],
    "example": "D: P = 9 − Q, S: P = 1 + Q, equilibrium P = 5 dollars, Q = 4; CS = PS = 8 dollars",
}


class EconConsumerProducerSurplus(BoardScene):
    def construct(self):
        self.title("Consumer and producer surplus")
        ax, labs = econ_axes()
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        d = line_on(ax, (0, 9), (8, 1), C1, "D")
        s = line_on(ax, (0, 1), (8, 9), C2, "S")
        self.play(Create(d), Create(s))
        g = dashed_to_axes(ax, 4, 5)
        e = Dot(ax.c2p(4, 5), color=HI, radius=0.1)
        pl = T("$5", 22, HI).next_to(ax.c2p(0, 5), LEFT, buff=0.1)
        ql = T("4", 22, HI).next_to(ax.c2p(4, 0), DOWN, buff=0.1)
        nums = VGroup(T("$9", 22, C1).next_to(ax.c2p(0, 9), LEFT, buff=0.1), T("$1", 22, C2).next_to(ax.c2p(0, 1), LEFT, buff=0.1))
        self.play(FadeIn(g), FadeIn(e), FadeIn(pl), FadeIn(ql), FadeIn(nums))
        self.caption("The market price is $5 for everyone.", wait=1.0)

        top = Line(ax.c2p(1, 8), ax.c2p(1, 5), color=HI, stroke_width=6)
        tl = T("$3", SMALL, HI).next_to(top, RIGHT, buff=0.1)
        p = side_panel(T("Willing to pay $8, pays $5:", SMALL, C1), T("surplus = $3", SMALL, HI), center_x=3.9, width=5.4)
        self.play(Create(top), Write(tl), Write(p))
        self.caption("A buyer's surplus: what they'd pay minus the price.", wait=1.4)

        cs = Polygon(ax.c2p(0, 9), ax.c2p(0, 5), ax.c2p(4, 5), stroke_width=0, fill_color=C1, fill_opacity=0.55)
        ps = Polygon(ax.c2p(0, 1), ax.c2p(0, 5), ax.c2p(4, 5), stroke_width=0, fill_color=C2, fill_opacity=0.55)
        csl = T("CS", SMALL).move_to(ax.c2p(1.3, 6.3))
        psl = T("PS", SMALL).move_to(ax.c2p(1.3, 3.7))
        lines = [T("CS = ½ × 4 × (9 − 5) = $8", SMALL, C1), T("PS = ½ × 4 × (5 − 1) = $8", SMALL, C2),
                 T("total surplus = $16", MID, HI)]
        p2 = side_panel(*lines, center_x=3.9, width=5.4)
        self.play(FadeOut(top), FadeOut(tl), FadeOut(p), FadeIn(cs), Write(csl), Write(p2[0]))
        self.caption("Consumer surplus: under demand, above the price.", color=C1, wait=1.4)
        self.play(FadeIn(ps), Write(psl), Write(p2[1]))
        self.caption("Producer surplus: above supply, below the price.", color=C2, wait=1.4)
        self.play(Write(p2[2]), Indicate(VGroup(cs, ps), color=HI, scale_factor=1.03))
        self.caption("At equilibrium the total surplus is as big as it gets.", color=HI, wait=1.6)
        self.ending("Which triangle is your problem asking about?")
