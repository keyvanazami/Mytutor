import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-price-ceiling",
    "title": "A binding price ceiling: shortage and deadweight loss",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 2: Supply and Demand",
    "ced_topics": ["2.8"],
    "concept": "A price ceiling set below equilibrium is binding: quantity demanded exceeds quantity supplied (a shortage), only the smaller quantity supplied is traded, and the lost trades between that quantity and the equilibrium quantity are deadweight loss; a binding floor above equilibrium causes a surplus",
    "description": "With D: P = 9 − Q and S: P = 1 + Q (equilibrium 5 dollars, 4 units), a ceiling line drops to 3 dollars: sellers supply 2, buyers want 6, a bracket marks the shortage of 4, and the triangle between Q = 2 and Q = 4 fills as deadweight loss (½ × 2 × 4 = 4 dollars).",
    "tags": ["price ceiling", "binding price ceiling", "shortage", "deadweight loss", "rent control", "price controls", "quantity demanded exceeds quantity supplied", "price floor", "surplus", "government intervention"],
    "aliases": ["why does a price ceiling cause a shortage", "where is the deadweight loss of a price ceiling", "is the price ceiling binding"],
    "example": "equilibrium 5 dollars and 4 units; ceiling 3 dollars: Qs = 2, Qd = 6, shortage 4, DWL 4 dollars",
}


class EconPriceCeiling(BoardScene):
    def construct(self):
        self.title("Price ceiling")
        ax, labs = econ_axes()
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        d = line_on(ax, (0, 9), (8, 1), C1, "D")
        s = line_on(ax, (0, 1), (8, 9), C2, "S")
        e = Dot(ax.c2p(4, 5), color=HI, radius=0.1)
        g = dashed_to_axes(ax, 4, 5)
        pl = T("$5", 22, HI).next_to(ax.c2p(0, 5), LEFT, buff=0.1)
        self.play(Create(d), Create(s))
        self.play(FadeIn(e), FadeIn(g), FadeIn(pl))
        self.caption("Free market: $5 and 4 units.", wait=0.8)

        y = ValueTracker(7.5)
        ceil = always_redraw(lambda: Line(ax.c2p(0, y.get_value()), ax.c2p(9.3, y.get_value()), color=C4, stroke_width=5))
        cl = always_redraw(lambda: T("ceiling", 22, C4).next_to(ax.c2p(9.3, y.get_value()), UP, buff=0.08).shift(LEFT * 0.4))
        self.play(Create(ceil), FadeIn(cl))
        self.caption("A ceiling above $5 does nothing: not binding.", wait=0.6)
        self.play(y.animate.set_value(3), run_time=2)
        ceil.clear_updaters()
        cl.clear_updaters()
        self.caption("Set below equilibrium, the ceiling binds.", color=C4, wait=0.8)
        qs = Dot(ax.c2p(2, 3), color=C2, radius=0.1)
        qd = Dot(ax.c2p(6, 3), color=C1, radius=0.1)
        gs = DashedLine(ax.c2p(2, 3), ax.c2p(2, 0), color=C2, stroke_width=2)
        gd = DashedLine(ax.c2p(6, 3), ax.c2p(6, 0), color=C1, stroke_width=2)
        qsl = T("Qs = 2", 22, C2).next_to(ax.c2p(2, 0), DOWN, buff=0.1)
        qdl = T("Qd = 6", 22, C1).next_to(ax.c2p(6, 0), DOWN, buff=0.1)
        br = BraceBetweenPoints(ax.c2p(6, 3), ax.c2p(2, 3), direction=DOWN, color=HI)
        brl = T("shortage", 22, HI).next_to(br, DOWN, buff=0.05)
        p = side_panel(T("At $3:", SMALL), T("buyers want 6, sellers offer 2", SMALL),
                       T("shortage = 6 − 2 = 4", SMALL, HI), center_x=4.0, width=5.2)
        self.play(FadeOut(g), FadeIn(qs), FadeIn(qd), Create(gs), Create(gd), FadeIn(qsl), FadeIn(qdl), Write(p[:2]))
        self.play(GrowFromCenter(br), Write(brl), Write(p[2]))
        self.caption("Quantity demanded beats quantity supplied: a shortage.", color=HI, wait=1.3)

        dwl = Polygon(ax.c2p(2, 7), ax.c2p(2, 3), ax.c2p(4, 5), stroke_width=0, fill_color=C3, fill_opacity=0.75)
        dl = T("DWL", 20, CHALK).move_to(ax.c2p(2.7, 5))
        p2 = side_panel(*[m.copy() for m in p], T("only 2 units trade", SMALL, C2),
                        T("DWL = ½ × 2 × (7 − 3) = $4", SMALL, C3), center_x=4.0, width=5.2)
        self.play(FadeOut(br), FadeOut(brl), FadeIn(dwl), Write(dl), Write(p2[3:]))
        self.caption("Trades between 2 and 4 units are lost: deadweight loss.", color=C3, wait=1.5)
        self.caption("A floor above equilibrium does the opposite: a surplus.", wait=1.3)
        self.ending("Is the price control in your problem binding?")
