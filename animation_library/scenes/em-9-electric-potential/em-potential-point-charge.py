import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-potential-point-charge",
    "title": "Electric potential of a point charge, V = kQ/r",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 9: Electric Potential",
    "ced_topics": ["9.2"],
    "concept": "The electric potential of a point charge is the scalar V = kQ/r (zero far away); equipotentials are circles around the charge, and moving a charge q changes its potential energy by qΔV",
    "description": "A +2 nC charge is drawn with equipotential circles at 1, 2 and 3 m labelled 18 V, 9 V and 6 V while a V(r) graph of 18/r is drawn beside it; doubling r halves V, and a test charge carried from 1 m to 3 m moves along the curve, giving ΔV = −12 V and ΔU = qΔV.",
    "tags": ["electric potential", "V = kQ/r", "point charge potential", "equipotential lines", "potential versus distance graph", "scalar potential", "potential difference", "change in potential energy q delta V", "volts"],
    "aliases": ["how does potential change with distance", "what is the potential near a point charge", "difference between potential and field"],
    "example": "Q = +2 nC, kQ = 18 V·m: V = 18 V at 1 m, 9 V at 2 m, 6 V at 3 m",
}


class EmPotentialPointCharge(BoardScene):
    def construct(self):
        self.title("Potential of a point charge")
        Q = np.array([-4.3, -0.1, 0])
        s = 0.8
        q = VGroup(Circle(radius=0.25, color=C3, fill_opacity=0.8), T("+", SMALL, BOARD)).move_to(Q)
        qlab = T("Q = +2 nC", SMALL, C3).move_to([-5.6, 2.55, 0])
        self.play(FadeIn(q), Write(qlab))
        ax, ex = board_axes((0, 4, 1), (0, 20, 5), x_len=5.2, y_len=3.8, x_label="r (m)", y_label="V (V)", size=20)
        VGroup(ax, ex).move_to([3.2, -0.3, 0])
        self.play(Create(ax), FadeIn(ex), run_time=0.8)
        curve = ax.plot(lambda r: 18 / r, x_range=[0.9, 4], color=C1, stroke_width=5)
        self.play(Create(curve), run_time=1.2)
        self.caption("V = kQ / r: a number at each point, no direction.", wait=0.8)
        rings, labs, dots = VGroup(), VGroup(), VGroup()
        for r, v in ((1, 18), (2, 9), (3, 6)):
            rings.add(Circle(radius=r * s, color=C2, stroke_width=3).move_to(Q))
            ang = PI / 2.6
            labs.add(T(f"{v} V", SMALL, C2).move_to(Q + (r * s + 0.05) * np.array([np.cos(ang), np.sin(ang), 0]) + RIGHT * 0.45 + UP * 0.05))
            dots.add(VGroup(Dot(ax.c2p(r, v), color=C2), dashed_to_axes(ax, r, v)))
        for i in range(3):
            self.play(Create(rings[i]), Write(labs[i]), FadeIn(dots[i]), run_time=0.8)
        self.caption("Equipotentials: circles of equal V around Q.", color=C2, wait=1.2)
        self.caption("Double r and V halves: 1/r, not 1/r².", wait=1.2)

        rt = ValueTracker(1.0)
        d = np.array([np.cos(-0.5), np.sin(-0.5), 0])
        tq = always_redraw(lambda: Dot(Q + d * s * rt.get_value(), color=HI, radius=0.11))
        gq = always_redraw(lambda: Dot(ax.c2p(rt.get_value(), 18 / rt.get_value()), color=HI, radius=0.11))
        self.play(FadeIn(tq), FadeIn(gq))
        self.play(rt.animate.set_value(3.0), run_time=2.0)
        res = VGroup(T("1 m → 3 m:", SMALL), T("ΔV = 6 − 18 = −12 V", SMALL, HI), T("ΔU = q ΔV", SMALL, HI)).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        res.move_to([4.2, 1.9, 0])
        self.play(Write(res))
        self.caption("Move a charge q: its energy changes by ΔU = q ΔV.", color=HI, wait=1.8)
        self.ending("Which two points' potentials does your problem need?")
