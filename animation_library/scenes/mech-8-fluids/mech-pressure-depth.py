import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-pressure-depth",
    "title": "Pressure increases with depth: P = P₀ + ρgh",
    "courses": ["AP Physics 1"],
    "unit": "Mech 8: Fluids",
    "ced_topics": ["8.1", "8.2"],
    "concept": "In a fluid at rest the pressure at depth h is the surface pressure plus ρgh, the weight per area of the fluid above; it acts equally in all directions and depends only on depth, not on the container's shape",
    "description": "A probe sinks into a tank of water open to the air. Pressure arrows push on it from all sides, equal in every direction and growing as it goes deeper, while a graph of absolute pressure against depth draws a straight line starting at P₀ = 1.01 × 10⁵ Pa with slope ρg. At 2 m, P = 101 000 + 1000 × 9.8 × 2 ≈ 120 600 Pa; the gauge pressure ρgh is 19 600 Pa.",
    "tags": ["pressure with depth", "hydrostatic pressure", "P = P0 + rho g h", "gauge pressure", "absolute pressure", "fluid pressure", "pressure acts in all directions", "density of water", "atmospheric pressure", "pressure vs depth graph"],
    "aliases": ["why does pressure increase with depth", "what is the difference between gauge and absolute pressure", "what is the pressure at the bottom of a pool"],
    "example": "water ρ = 1000 kg/m³, g = 9.8 m/s², h = 2 m: ρgh = 19 600 Pa, P ≈ 1.21 × 10⁵ Pa",
}


class MechPressureDepth(BoardScene):
    def construct(self):
        self.title("Pressure grows with depth")
        top, bot, lx, rx = 1.6, -2.5, -6.0, -1.6
        tank = VGroup(Line([lx, 2.4, 0], [lx, bot, 0]), Line([lx, bot, 0], [rx, bot, 0]), Line([rx, bot, 0], [rx, 2.4, 0])).set_color(GREY_B).set_stroke(width=4)
        water = Rectangle(width=rx - lx, height=top - bot, stroke_width=0, fill_color=BLUE_D, fill_opacity=0.45).move_to([(lx + rx) / 2, (top + bot) / 2, 0])
        surf = T("P₀ (air)", 24, GREY_A).move_to([(lx + rx) / 2, top + 0.35, 0])
        self.play(Create(tank), FadeIn(water), FadeIn(surf), run_time=1.0)
        sc = 1.5   # screen units per metre (0 .. 2 m)
        h = ValueTracker(0.05)
        cx = (lx + rx) / 2
        probe = always_redraw(lambda: Dot([cx, top - h.get_value() * sc, 0], color=HI, radius=0.12))

        def arrows():
            p = np.array([cx, top - h.get_value() * sc, 0])
            ln = 0.2 + 0.32 * h.get_value()
            g = VGroup()
            for d in (UP, DOWN, LEFT, RIGHT, UL, UR, DL, DR):
                d = d / np.linalg.norm(d)
                g.add(Arrow(p + d * (0.18 + ln), p + d * 0.18, buff=0, color=C3, stroke_width=4,
                            max_tip_length_to_length_ratio=0.35))
            return g

        arr = always_redraw(arrows)
        self.add(probe, arr)
        ax, ex = board_axes((0, 2, 0.5), (0, 3, 1), x_len=4.4, y_len=3.4, numbers=False, x_label="", y_label="")
        ax.move_to([3.4, -0.3, 0])
        exl = VGroup(*[T(f"{v:g}", 20, GREY_A).next_to(ax.c2p(v, 0), DOWN, buff=0.1) for v in (1, 2)],
                     T("depth h (m)", 22, GREY_A).next_to(ax.c2p(1, 0), DOWN, buff=0.45),
                     T("P", 24, GREY_A).next_to(ax.y_axis.get_end(), LEFT, buff=0.12),
                     T("P₀", 22, GREY_A).next_to(ax.c2p(0, 1), LEFT, buff=0.1))
        self.play(Create(ax), FadeIn(exl))
        P = lambda d: 1 + 0.9 * d   # display units: P₀ then slope ρg
        line = always_redraw(lambda: Line(ax.c2p(0, P(0)), ax.c2p(h.get_value(), P(h.get_value())), color=C1, stroke_width=4))
        pdot = always_redraw(lambda: Dot(ax.c2p(h.get_value(), P(h.get_value())), color=HI, radius=0.08))
        self.add(line, pdot)
        self.caption("Pressure pushes equally in all directions.", wait=0.8)
        self.play(h.animate.set_value(2.0), run_time=3.2, rate_func=linear)
        self.caption("Deeper means more water above: P = P₀ + ρgh.", wait=1.6)
        gauge = DashedLine(ax.c2p(0, 1), ax.c2p(2, 1), color=GREY_A, stroke_width=2)
        br = Line(ax.c2p(2, 1), ax.c2p(2, P(2)), color=C2, stroke_width=6)
        brl = T("ρgh", 24, C2).next_to(br, RIGHT, buff=0.1)
        self.play(Create(gauge), Create(br), FadeIn(brl))
        panel = VGroup(T("at 2 m: ρgh = 1000 × 9.8 × 2", 24, C2), T("= 19 600 Pa (gauge)", 24, C2),
                       T("P ≈ 1.21 × 10⁵ Pa (absolute)", 24, HI)).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        panel.move_to([3.2, 2.35, 0])
        fit_width(panel, 6.0)
        self.play(Write(panel), run_time=1.4)
        self.caption("Gauge pressure is just the ρgh part.", wait=1.6)
        self.caption("Only depth matters, not the tank's shape.", wait=1.4)
        self.ending("How deep is the point in your problem?")
