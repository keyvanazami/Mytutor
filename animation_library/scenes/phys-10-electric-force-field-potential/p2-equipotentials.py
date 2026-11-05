import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-equipotentials",
    "title": "Equipotential lines, electric potential and potential energy",
    "courses": ["AP Physics 2"],
    "unit": "Phys 10: Electric Force, Field, and Potential",
    "ced_topics": ["10.4", "10.5"],
    "concept": "Equipotentials are surfaces of equal electric potential V, always perpendicular to field lines; moving along one takes no work, and moving a charge q between potentials changes its potential energy by ΔU = qΔV",
    "description": "Around a +1 nC charge, radial field lines appear, then circles at 30 V, 20 V and 10 V (V = kQ/r at 0.3, 0.45 and 0.9 m). A +2 μC test charge slides along the 20 V circle with ΔU = 0, then moves outward from the 30 V circle to the 10 V circle while a panel computes ΔU = qΔV = 2 μC × (−20 V) = −40 μJ, so it gains 40 μJ of kinetic energy.",
    "tags": ["equipotential lines", "electric potential", "voltage", "V = kQ/r", "electric potential energy", "ΔU = qΔV", "work done by electric field", "perpendicular to field lines", "potential difference", "conservation of energy charges"],
    "aliases": ["what is an equipotential line", "why is no work done along an equipotential", "how do I find the change in potential energy of a charge"],
    "example": "Q = +1 nC: 30 V at 0.3 m, 20 V at 0.45 m, 10 V at 0.9 m; q = +2 μC moved from 30 V to 10 V",
}


class P2Equipotentials(BoardScene):
    def construct(self):
        self.title("Equipotentials and energy")
        c = np.array([-3.3, 0.1, 0])
        sc = 2.8
        src = VGroup(Circle(radius=0.28, color=C3).set_fill(C3, 0.7), T("+", MID)).move_to(c)
        self.play(FadeIn(src), run_time=0.5)
        rays = VGroup(*[Arrow(c + 0.35 * np.array([np.cos(a), np.sin(a), 0]), c + 2.75 * np.array([np.cos(a), np.sin(a), 0]),
                              buff=0, color=GREY_B, stroke_width=2.5, tip_length=0.18)
                        for a in np.arange(0, TAU, TAU / 8) + TAU / 16])
        self.play(LaggedStart(*[GrowArrow(r) for r in rays], lag_ratio=0.08), run_time=1.0)
        self.caption("Field lines point straight out from +1 nC.", wait=0.8)
        cols = [C3, HI, C2]
        circles, labs = VGroup(), VGroup()
        for (rm, v), col in zip([(0.3, 30), (0.45, 20), (0.9, 10)], cols):
            ci = DashedVMobject(Circle(radius=rm * sc, color=col, stroke_width=3), num_dashes=int(18 + 30 * rm)).move_to(c)
            circles.add(ci)
            a = -PI / 4 if v == 20 else 0.0
            labs.add(T(f"{v} V", 22, col).move_to(c + rm * sc * np.array([np.cos(a), np.sin(a), 0])))
        for l in labs:
            l.add_to_back(BackgroundRectangle(l, color=BOARD, fill_opacity=0.9, buff=0.04))
        self.play(LaggedStart(*[Create(ci) for ci in circles], lag_ratio=0.3), FadeIn(labs), run_time=1.6)
        self.caption("Equipotentials: circles of equal V = kQ/r.", wait=1.2)
        rr = 0.45 * sc
        ang = ValueTracker(PI / 2)
        q = always_redraw(lambda: VGroup(Circle(radius=0.15, color=C4).set_fill(C4, 1),
                                         T("+", 20)).move_to(c + rr * np.array([np.cos(ang.get_value()), np.sin(ang.get_value()), 0])))
        self.play(FadeIn(q))
        self.play(ang.animate.set_value(PI * 1.15), run_time=1.6)
        self.caption("Along an equipotential: ΔV = 0, so no work.", wait=1.0)
        self.remove(q)
        d = np.array([np.cos(PI / 2 - 0.35), np.sin(PI / 2 - 0.35), 0])
        q2 = VGroup(Circle(radius=0.15, color=C4).set_fill(C4, 1), T("+", 20)).move_to(c + 0.3 * sc * d)
        self.add(q2)
        panel = side_panel(T("q = +2 μC: 30 V → 10 V", SMALL, C4), T("ΔU = q ΔV", MID, HI),
                           T("= 2 μC × (10 − 30) V", SMALL), T("= −40 μJ", SMALL, C3),
                           T("KE gains +40 μJ", SMALL, C2), center_x=3.9, width=5.0, top=2.5, buff=0.3)
        self.play(Write(panel[0]), run_time=0.8)
        self.play(q2.animate.move_to(c + 0.9 * sc * d), run_time=1.8)
        self.play(Write(panel[1:]), run_time=1.6)
        self.caption("The field pushes it out: U drops, KE rises.", wait=1.4)
        self.play(*[Indicate(r, color=HI) for r in rays[:3]], run_time=1.0)
        self.caption("Field lines cross equipotentials at 90°.", wait=1.2)
        self.ending("What is V at the start and end of your charge's path?")
