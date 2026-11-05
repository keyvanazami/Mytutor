import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-demand-supply-shifts",
    "title": "Shifts in demand and supply and the new equilibrium",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 2: Supply and Demand",
    "ced_topics": ["2.1", "2.2", "2.7"],
    "concept": "A change in a non-price determinant shifts the whole demand or supply curve; the market moves along the other curve to a new equilibrium, so an increase in demand raises price and quantity while a decrease in supply raises price and lowers quantity",
    "description": "Demand and supply cross at P = 5, Q = 5; income rises for a normal good so demand shifts right and equilibrium moves up along supply to P = 6, Q = 6; then an input cost rises, supply shifts left and equilibrium moves up along the new demand to P = 7, Q = 5, with dashed guides to both axes each time.",
    "tags": ["supply and demand", "shift in demand", "shift in supply", "change in quantity demanded", "new equilibrium price", "equilibrium quantity", "determinants of demand", "determinants of supply", "increase in demand", "decrease in supply"],
    "aliases": ["what happens to price and quantity when demand increases", "shift vs movement along the curve", "how to draw a supply shift"],
    "example": "equilibrium (5, 5); demand +2 → (6, 6); supply −2 → (5, 7)",
}


class EconDemandSupplyShifts(BoardScene):
    def construct(self):
        self.title("Shifting demand and supply")
        ax, labs = econ_axes()
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        d = line_on(ax, (0.5, 9.5), (8, 2), C1, "D₁")
        s = line_on(ax, (2, 2), (9, 9), C2, "S₁")
        self.play(Create(d), Create(s))

        def eq(x, y, k):
            dot = Dot(ax.c2p(x, y), color=HI, radius=0.1)
            g = dashed_to_axes(ax, x, y)
            pl = T(f"P{k}", 22, HI).next_to(ax.c2p(0, y), LEFT, buff=0.1)
            ql = T(f"Q{k}", 22, HI).next_to(ax.c2p(x, 0), DOWN, buff=0.1)
            return VGroup(g, dot, pl, ql)

        e1 = eq(5, 5, "₁")
        self.play(FadeIn(e1))
        self.caption("Equilibrium: where demand meets supply.", wait=1.0)
        d2 = line_on(ax, (2.5, 9.5), (10, 2), C1, "D₂")
        e2 = eq(6, 6, "₂")
        ghost = d.copy().set_opacity(0.3)
        arr = Arrow(ax.c2p(3, 7), ax.c2p(5, 7), buff=0, color=C1, stroke_width=5)
        p1 = side_panel(T("Income rises (normal good):", SMALL, C1), T("demand shifts right", SMALL, C1),
                        T("P ↑   Q ↑", MID, HI), center_x=3.9, width=5.4)
        self.play(FadeIn(ghost), GrowArrow(arr), Write(p1[:2]))
        self.play(ReplacementTransform(d, d2), e1.animate.set_opacity(0.3), run_time=1.5)
        self.play(FadeIn(e2), Write(p1[2]))
        self.caption("New demand: slide up along supply to a new equilibrium.", color=C1, wait=1.4)

        s2 = line_on(ax, (0, 2), (7, 9), C2, "S₂")
        e3 = eq(5, 7, "₃")
        ghost2 = s.copy().set_opacity(0.3)
        arr2 = Arrow(ax.c2p(7, 4.6), ax.c2p(5, 4.6), buff=0, color=C2, stroke_width=5)
        p2 = side_panel(*[m.copy() for m in p1], T("Input costs rise:", SMALL, C2), T("supply shifts left", SMALL, C2),
                        T("P ↑   Q ↓", MID, HI), center_x=3.9, width=5.4)
        self.play(FadeOut(arr), FadeOut(e1), FadeIn(ghost2), GrowArrow(arr2), Write(p2[3:5]))
        self.play(ReplacementTransform(s, s2), e2.animate.set_opacity(0.3), run_time=1.5)
        self.play(FadeIn(e3), Write(p2[5]))
        self.caption("Less supply: price rises, quantity falls.", color=C2, wait=1.4)
        self.caption("Shift one curve, then read the new crossing.", wait=1.3)
        self.ending("Which curve shifts in your problem, and which way?")
