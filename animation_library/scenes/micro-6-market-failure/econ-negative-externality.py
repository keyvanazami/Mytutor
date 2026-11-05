import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-negative-externality",
    "title": "Negative externality: MSC above MPC, overproduction and a Pigouvian tax",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 6: Market Failure and the Role of Government",
    "ced_topics": ["6.1", "6.2", "6.4"],
    "concept": "When production harms third parties, marginal social cost (MSC) = marginal private cost (MPC) + marginal external cost, so the market (MPC = MSB) produces more than the socially optimal quantity (MSC = MSB), creating deadweight loss; a per-unit (Pigouvian) tax equal to the external cost moves the market to the optimum",
    "description": "A factory's MPC (supply) and demand (MPB = MSB) meet at Q = 6, P = 4; the pollution cost of 3 dollars per unit lifts MSC above MPC, which meets demand at the social optimum Q = 4, P = 6; the triangle between Q = 4 and Q = 6 under MSC and above demand fills as deadweight loss, then a 3 dollar per-unit tax moves MPC onto MSC and the market lands on the optimum.",
    "tags": ["negative externality", "marginal social cost", "marginal private cost", "MSC MPC", "overproduction", "deadweight loss externality", "Pigouvian tax", "pollution", "socially optimal quantity", "market failure"],
    "aliases": ["why does a negative externality cause overproduction", "where is the deadweight loss of pollution", "how does a tax fix an externality"],
    "example": "MPC: P = 1 + Q/2, MSC = MPC + 3, D: P = 10 − Q; market Q = 6, optimum Q = 4, tax 3 dollars",
}


class EconNegativeExternality(BoardScene):
    def construct(self):
        self.title("Negative externality")
        ax, labs = econ_axes()
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        d = line_on(ax, (1, 9), (9.4, 0.6), C1, "D = MSB")
        mpc = line_on(ax, (0, 1), (9.4, 5.7), C2, "MPC = S")
        self.play(Create(d), Create(mpc))
        m = Dot(ax.c2p(6, 4), color=C2, radius=0.1)
        mg = dashed_to_axes(ax, 6, 4)
        ml = T("Qmkt", 22, C2).next_to(ax.c2p(6, 0), DOWN, buff=0.1)
        self.play(FadeIn(m), FadeIn(mg), FadeIn(ml))
        self.caption("The market only counts the firm's own costs.", color=C2, wait=0.8)
        msc = line_on(ax, (0, 4), (9.4, 8.7), C3, "MSC")
        arr = Arrow(ax.c2p(8, 5.1), ax.c2p(8, 7.9), buff=0, color=C3, stroke_width=5)
        al = T("pollution $3", 22, C3).next_to(arr, RIGHT, buff=0.08)
        self.play(GrowArrow(arr), FadeIn(al))
        self.play(TransformFromCopy(mpc, msc), run_time=1.3)
        self.caption("Society also pays the pollution: MSC is higher.", color=C3, wait=0.8)
        o = Dot(ax.c2p(4, 6), color=HI, radius=0.1)
        og = dashed_to_axes(ax, 4, 6)
        ol = T("Q*", 22, HI).next_to(ax.c2p(4, 0), DOWN, buff=0.1)
        self.play(FadeOut(arr), FadeOut(al), FadeIn(o), FadeIn(og), FadeIn(ol))
        self.caption("Best for society: MSC = MSB at Q* = 4.", color=HI, wait=1.0)
        dwl = Polygon(ax.c2p(4, 6), ax.c2p(6, 7), ax.c2p(6, 4), stroke_width=0, fill_color=C4, fill_opacity=0.75)
        p = side_panel(T("market makes 6, best is 4", SMALL, C2), T("units 5 and 6 cost society", SMALL),
                       T("more than they are worth", SMALL), T("DWL = ½ × 3 × 2 = $3", SMALL, C4), T("Fix: Pigouvian tax of $3", SMALL, HI), center_x=4.3, width=4.6)
        self.play(FadeIn(dwl), Write(p[:4]))
        self.caption("Overproduction: deadweight loss.", color=C4, wait=1.3)
        self.play(Write(p[4]))
        self.play(mpc.animate.shift(ax.c2p(0, 3) - ax.c2p(0, 0)).set_opacity(0.0), FadeOut(dwl), FadeOut(m), FadeOut(mg), run_time=1.5)
        self.play(Indicate(o, color=HI, scale_factor=1.8))
        self.caption("The tax makes the firm pay the full cost: Q falls to 4.", color=HI, wait=1.6)
        self.ending("Who bears the external cost in your problem?")
