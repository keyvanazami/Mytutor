import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-pv-work-first-law",
    "title": "Work on a PV diagram and the first law of thermodynamics",
    "courses": ["AP Physics 2"],
    "unit": "Phys 9: Thermodynamics",
    "ced_topics": ["9.4"],
    "concept": "The work done on a gas is minus the area under its path on a PV diagram, and the first law ΔU = Q + W balances heat, work and internal energy",
    "description": "A gas expands at a constant 200 kPa from 1 L to 3 L: the state point slides right along the PV diagram and the area under the path fills in, 400 J. Because the gas expands, the work done on it is W = −400 J. With Q = +1000 J of heat added, the first law gives ΔU = 1000 − 400 = 600 J, so the gas warms up.",
    "tags": ["PV diagram", "work done on a gas", "area under PV curve", "first law of thermodynamics", "ΔU = Q + W", "isobaric expansion", "internal energy", "heat added", "sign convention work", "thermodynamic process"],
    "aliases": ["how do I find work from a PV diagram", "is work positive or negative when a gas expands", "how to use the first law of thermodynamics"],
    "example": "isobaric expansion at 200 kPa from 1 L to 3 L, Q = +1000 J",
}


class P2PvWorkFirstLaw(BoardScene):
    def construct(self):
        self.title("PV work and the first law")
        ax, extras = board_axes((0, 4, 1), (0, 300, 100), x_len=6.0, y_len=4.2, x_label="V (L)", y_label="P (kPa)", size=20)
        VGroup(ax, extras).move_to([-3.0, -0.1, 0])
        self.play(Create(ax), FadeIn(extras), run_time=0.8)
        v = ValueTracker(1)
        dot = always_redraw(lambda: Dot(ax.c2p(v.get_value(), 200), color=HI, radius=0.11))
        path = always_redraw(lambda: Line(ax.c2p(1, 200), ax.c2p(v.get_value(), 200), color=HI, stroke_width=5))
        area = always_redraw(lambda: Polygon(ax.c2p(1, 0), ax.c2p(1, 200), ax.c2p(max(v.get_value(), 1.001), 200),
                                             ax.c2p(max(v.get_value(), 1.001), 0), stroke_width=0, fill_color=C1, fill_opacity=0.45))
        self.add(area, path, dot)
        self.caption("Gas expands at a constant 200 kPa.", wait=0.5)
        self.play(v.animate.set_value(3), run_time=2.5)
        arrow = Arrow(ax.c2p(1.6, 230), ax.c2p(2.6, 230), buff=0, color=HI, stroke_width=5)
        self.play(GrowArrow(arrow))
        self.caption("The area under the path is the work.", wait=1.2)
        a = T("area = PΔV", SMALL, C1)
        a2 = T("= 200 000 Pa × 0.002 m³", SMALL, C1)
        a3 = T("= 400 J", SMALL, C1)
        panel = side_panel(a, a2, a3, center_x=3.9, width=5.4, top=2.5, buff=0.25)
        self.play(Write(panel), run_time=1.5)
        self.caption("Gas expands, so work done ON it: W = −400 J.", color=C3, wait=1.6)
        f1 = T("ΔU = Q + W", MID, HI)
        f2 = T("= 1000 J + (−400 J)", SMALL)
        f3 = T("= +600 J  (gas warms)", SMALL, C2)
        p2 = VGroup(f1, f2, f3).arrange(DOWN, aligned_edge=LEFT, buff=0.25).next_to(panel, DOWN, buff=0.5, aligned_edge=LEFT)
        self.play(Write(f1))
        self.caption("Add Q = +1000 J of heat during the expansion.", wait=0.6)
        self.play(Write(f2), run_time=1)
        self.play(Write(f3), run_time=1)
        self.caption("Heat in minus work out stays as internal energy.", wait=1.6)
        self.ending("Does your gas expand or get compressed? Pick W's sign.")
