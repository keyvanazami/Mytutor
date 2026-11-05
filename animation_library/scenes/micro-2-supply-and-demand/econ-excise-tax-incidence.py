import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-excise-tax-incidence",
    "title": "Per-unit tax: incidence, tax revenue and deadweight loss",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 2: Supply and Demand",
    "ced_topics": ["2.8"],
    "concept": "A per-unit (excise) tax on sellers shifts supply up by the tax, opening a wedge between the price buyers pay and the price sellers keep; the side that is less elastic (steeper) bears more of the tax, the rectangle is tax revenue and the lost triangle is deadweight loss",
    "description": "Demand P = 10 − Q and supply P = 1 + Q/2 meet at 4 dollars and 6 units; a 3 dollar tax lifts supply to S + tax, quantity falls to 4, buyers now pay 6 dollars (+2) and sellers keep 3 dollars (−1), so buyers with the steeper curve bear 2 of the 3 dollars; the revenue rectangle 3 × 4 = 12 dollars and the deadweight loss triangle ½ × 3 × 2 = 3 dollars fill in.",
    "tags": ["excise tax", "per-unit tax", "tax incidence", "tax burden", "who pays the tax", "tax revenue", "deadweight loss of a tax", "elasticity and tax burden", "price buyers pay", "price sellers receive"],
    "aliases": ["who bears the burden of a tax", "how to find tax revenue on a graph", "deadweight loss from a tax"],
    "example": "D: P = 10 − Q, S: P = 1 + Q/2, tax 3 dollars: Pb = 6, Ps = 3, Q = 4, revenue 12, DWL 3",
}


class EconExciseTaxIncidence(BoardScene):
    def construct(self):
        self.title("Who pays a per-unit tax?")
        ax, labs = econ_axes()
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        d = line_on(ax, (1, 9), (9, 1), C1, "D")
        s = line_on(ax, (0, 1), (9.4, 5.7), C2, "S")
        e = Dot(ax.c2p(6, 4), color=HI, radius=0.1)
        g = dashed_to_axes(ax, 6, 4)
        p0 = T("$4", 22, HI).next_to(ax.c2p(0, 4), LEFT, buff=0.1)
        self.play(Create(d), Create(s))
        self.play(FadeIn(e), FadeIn(g), FadeIn(p0))
        self.caption("Before the tax: $4 and 6 units.", wait=0.8)

        st = line_on(ax, (0, 4), (9.4, 8.7), C3, "S + tax")
        up = Arrow(ax.c2p(8, 5), ax.c2p(8, 8), buff=0, color=C3, stroke_width=5)
        upl = T("$3", 22, C3).next_to(up, RIGHT, buff=0.08)
        self.play(GrowArrow(up), FadeIn(upl))
        self.play(TransformFromCopy(s, st), run_time=1.3)
        self.caption("A $3 tax per unit lifts supply up by $3.", color=C3, wait=1.0)

        e2 = Dot(ax.c2p(4, 6), color=HI, radius=0.1)
        gb = dashed_to_axes(ax, 4, 6)
        gs = DashedLine(ax.c2p(4, 3), ax.c2p(0, 3), color=GREY_A, stroke_width=2)
        pb = T("$6", 22, C1).next_to(ax.c2p(0, 6), LEFT, buff=0.1)
        ps = T("$3", 22, C2).next_to(ax.c2p(0, 3), LEFT, buff=0.1)
        lines = [T("buyers pay $6  (+$2)", SMALL, C1), T("sellers keep $3  (−$1)", SMALL, C2),
                 T("revenue = $3 × 4 = $12", SMALL, C3), T("DWL = ½ × 3 × 2 = $3", SMALL, C4)]
        p = side_panel(*lines, center_x=4.0, width=5.2)
        self.play(FadeOut(up), FadeOut(upl), e.animate.set_opacity(0.3), FadeIn(e2), FadeIn(gb), Create(gs),
                  FadeIn(pb), FadeIn(ps), FadeOut(p0))
        self.play(Write(p[0]), Write(p[1]))
        self.caption("Quantity falls to 4. The wedge is the $3 tax.", wait=1.2)
        self.caption("Steeper (less elastic) demand: buyers bear more.", color=C1, wait=1.4)
        rev = Rectangle(width=ax.c2p(4, 0)[0] - ax.c2p(0, 0)[0], height=ax.c2p(0, 6)[1] - ax.c2p(0, 3)[1],
                        stroke_width=0, fill_color=C3, fill_opacity=0.45).move_to(ax.c2p(2, 4.5))
        dwl = Polygon(ax.c2p(4, 6), ax.c2p(4, 3), ax.c2p(6, 4), stroke_width=0, fill_color=C4, fill_opacity=0.75)
        self.play(FadeIn(rev), Write(p[2]))
        self.play(FadeIn(dwl), Write(p[3]))
        self.caption("Rectangle: tax revenue. Triangle: lost trades.", wait=1.6)
        self.ending("Which side of your market is less elastic?")
