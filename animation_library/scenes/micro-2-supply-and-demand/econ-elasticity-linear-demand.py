import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-elasticity-linear-demand",
    "title": "Price elasticity along a straight demand curve and total revenue",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 2: Supply and Demand",
    "ced_topics": ["2.3"],
    "concept": "Along a straight-line demand curve the slope is constant but elasticity is not: demand is elastic above the midpoint, unit elastic at it and inelastic below it, which is why total revenue (P × Q) rises as price falls in the elastic part and falls in the inelastic part (the total revenue test)",
    "description": "On demand P = 10 − Q a point slides from P = 8 down to P = 2 while its total revenue rectangle P × Q is redrawn: 8 × 2 = 16, 5 × 5 = 25 at the midpoint (largest, unit elastic), 2 × 8 = 16; the upper half is labelled elastic and the lower half inelastic.",
    "tags": ["price elasticity of demand", "elastic", "inelastic", "unit elastic", "total revenue test", "linear demand curve", "midpoint", "elasticity vs slope", "total revenue rectangle", "percent change in quantity"],
    "aliases": ["why is elasticity different along a straight line", "what is the total revenue test", "if price falls does revenue rise"],
    "example": "D: P = 10 − Q; TR = 16 at P = 8, 25 at P = 5, 16 at P = 2",
}


class EconElasticityLinearDemand(BoardScene):
    def construct(self):
        self.title("Elasticity along a demand curve")
        ax, labs = econ_axes()
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        d = line_on(ax, (0, 10), (10, 0), C1, "D")
        self.play(Create(d))
        self.caption("A straight demand line has the same slope everywhere...", wait=0.6)
        q = ValueTracker(2)
        rect = always_redraw(lambda: Rectangle(
            width=ax.c2p(q.get_value(), 0)[0] - ax.c2p(0, 0)[0], height=ax.c2p(0, 10 - q.get_value())[1] - ax.c2p(0, 0)[1],
            stroke_color=HI, stroke_width=2, fill_color=HI, fill_opacity=0.3).move_to(ax.c2p(q.get_value() / 2, (10 - q.get_value()) / 2)))
        dot = always_redraw(lambda: Dot(ax.c2p(q.get_value(), 10 - q.get_value()), color=HI, radius=0.1))
        tr = always_redraw(lambda: side_panel(
            T(f"P = {10 - q.get_value():.0f}   Q = {q.get_value():.0f}", SMALL),
            T(f"TR = P × Q = {(10 - q.get_value()) * q.get_value():.0f}", MID, HI), center_x=4.0, width=5.0))
        self.play(FadeIn(rect), FadeIn(dot), FadeIn(tr))
        self.caption("...but revenue P × Q changes as price falls.", color=HI, wait=0.8)
        self.play(q.animate.set_value(5), run_time=2.5)
        self.wait(0.6)
        self.caption("From P = 8 to 5, revenue rises: demand is elastic.", color=C2, wait=0.6)
        self.play(q.animate.set_value(8), run_time=2.5)
        self.caption("Below the midpoint, revenue falls: inelastic.", color=C3, wait=0.6)
        for m in (rect, dot, tr):
            m.clear_updaters()
        el = Line(ax.c2p(0, 10), ax.c2p(5, 5), color=C2, stroke_width=9)
        inel = Line(ax.c2p(5, 5), ax.c2p(10, 0), color=C3, stroke_width=9)
        mid = Dot(ax.c2p(5, 5), color=CHALK, radius=0.12)
        elt = T("elastic", SMALL, C2).next_to(ax.c2p(2.5, 7.5), UR, buff=0.1)
        inl = T("inelastic", SMALL, C3).next_to(ax.c2p(7.5, 2.5), UR, buff=0.1)
        mt = T("unit elastic", 22, CHALK).next_to(mid, UR, buff=0.1)
        summ = side_panel(T("Total revenue test:", SMALL), T("P ↓, TR ↑  → elastic", SMALL, C2),
                          T("TR largest  → unit elastic", SMALL), T("P ↓, TR ↓  → inelastic", SMALL, C3),
                          center_x=4.0, width=5.0)
        self.play(FadeOut(rect), FadeOut(dot), FadeOut(tr), Create(el), Create(inel), FadeIn(mid), Write(elt), Write(inl), Write(mt))
        self.play(Write(summ))
        self.caption("Same slope, different elasticity at every point.", wait=1.8)
        self.ending("Where on the demand curve is the price in your problem?")
