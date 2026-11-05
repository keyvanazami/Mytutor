import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-rc-charging",
    "title": "Charging a capacitor in an RC circuit",
    "courses": ["AP Physics 2"],
    "unit": "Phys 11: Electric Circuits",
    "ced_topics": ["11.8"],
    "concept": "When an uncharged capacitor is connected through a resistor, the current starts at ε/R and decays while the capacitor's voltage rises toward ε; the time constant τ = RC sets how fast, with 63% of the final voltage reached after one τ",
    "description": "A 10 V battery charges a 2 mF capacitor through a 1 kΩ resistor. Charge dots stream quickly at first and + and − signs pile up on the plates. Two graphs trace V_C rising from 0 toward 10 V and I falling from 10 mA toward 0. At t = τ = RC = 2 s dashed lines mark V_C ≈ 6.3 V and I ≈ 3.7 mA; by 10 s the plates are full and the dots stop.",
    "tags": ["RC circuit", "capacitor charging", "time constant RC", "exponential charging curve", "current decays", "63 percent", "capacitor voltage", "uncharged capacitor acts like a wire", "fully charged capacitor open circuit", "transient current"],
    "aliases": ["what happens to current when a capacitor charges", "what is the RC time constant", "how does a capacitor act right after the switch closes"],
    "example": "ε = 10 V, R = 1 kΩ, C = 2 mF, τ = 2 s, I₀ = 10 mA",
}

TAU_ = 2.0


class P2RcCharging(BoardScene):
    def construct(self):
        self.title("Charging a capacitor")
        l, r, b, t = -5.6, -1.9, -1.9, 1.7
        wire = Polygon([l, b, 0], [l, t, 0], [r, t, 0], [r, b, 0], color=GREY_A, stroke_width=3)
        self.play(Create(wire), run_time=0.7)
        cy = (b + t) / 2
        gaps = VGroup(Line([l, cy - 0.3, 0], [l, cy + 0.3, 0]), Line([l + 1.1, t, 0], [l + 2.7, t, 0]),
                      Line([r, cy - 0.2, 0], [r, cy + 0.2, 0])).set_stroke(BOARD, 8)
        bat = VGroup(Line([l - 0.36, cy + 0.12, 0], [l + 0.36, cy + 0.12, 0], stroke_width=4),
                     Line([l - 0.18, cy - 0.12, 0], [l + 0.18, cy - 0.12, 0], stroke_width=7)).set_color(CHALK)
        pts = [[l + 1.1, t, 0]] + [[l + 1.1 + 1.6 * (i + 0.5) / 6, t + (0.18 if i % 2 == 0 else -0.18), 0] for i in range(6)] + [[l + 2.7, t, 0]]
        res = VMobject(color=C3, stroke_width=4).set_points_as_corners(pts)
        plates = VGroup(Line([r - 0.55, cy + 0.2, 0], [r + 0.55, cy + 0.2, 0]), Line([r - 0.55, cy - 0.2, 0], [r + 0.55, cy - 0.2, 0])).set_stroke(C1, 5)
        labs = VGroup(T("10 V", SMALL).next_to(bat, LEFT, buff=0.12), T("1 kΩ", SMALL, C3).next_to(res, UP, buff=0.12),
                      T("2 mF", SMALL, C1).next_to(plates, RIGHT, buff=0.15))
        self.add(gaps)
        self.play(FadeIn(bat), Create(res), Create(plates), FadeIn(labs), run_time=0.8)
        tt = ValueTracker(0.0)
        vc = lambda x: 10 * (1 - np.exp(-x / TAU_))
        cur = lambda x: 10 * np.exp(-x / TAU_)
        phase = ValueTracker(0.0)
        phase.add_updater(lambda m, dt: m.increment_value(dt * 0.07 * cur(tt.get_value()) / 10 * 3))
        self.add(phase)
        loop = VMobject().set_points_as_corners([[l, b, 0], [l, t, 0], [r, t, 0], [r, b, 0], [l, b, 0]])

        def dots():
            g = VGroup()
            for k in range(16):
                a = (k / 16 + phase.get_value()) % 1
                p = loop.point_from_proportion(a)
                if abs(p[0] - r) < 1e-3 and abs(p[1] - cy) < 0.3:
                    continue
                g.add(Dot(p, radius=0.06, color=HI).set_opacity(min(1, 0.15 + cur(tt.get_value()) / 6)))
            return g
        flow_d = always_redraw(dots)

        def signs():
            n = int(round(vc(tt.get_value()) / 10 * 5))
            g = VGroup()
            for i in range(n):
                x = r - 0.4 + 0.2 * i
                g.add(T("+", 22, C3).move_to([x, cy + 0.42, 0]), T("−", 22, C1).move_to([x, cy - 0.42, 0]))
            return g
        sg = always_redraw(signs)
        # graphs
        a1 = Axes(x_range=[0, 10, 2], y_range=[0, 10, 5], x_length=5.0, y_length=1.7,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": False}).move_to([3.5, 1.45, 0])
        a2 = a1.copy().move_to([3.5, -1.3, 0])
        lab1 = VGroup(T("V_C (V)", 22, C2).next_to(a1, UP, buff=0.08).align_to(a1, LEFT),
                      T("10", 20, GREY_A).next_to(a1.c2p(0, 10), LEFT, buff=0.1))
        lab2 = VGroup(T("I (mA)", 22, C3).next_to(a2, UP, buff=0.08).align_to(a2, LEFT),
                      T("10", 20, GREY_A).next_to(a2.c2p(0, 10), LEFT, buff=0.1),
                      T("t (s)", 22, GREY_A).next_to(a2.x_axis, RIGHT, buff=0.1),
                      VGroup(*[T(str(v), 18, GREY_A).next_to(a2.c2p(v, 0), DOWN, buff=0.08) for v in (2, 4, 6, 8, 10)]))
        self.play(Create(a1), Create(a2), FadeIn(lab1), FadeIn(lab2), run_time=0.8)
        g1 = always_redraw(lambda: a1.plot(vc, x_range=[0, max(tt.get_value(), 0.01)], color=C2, stroke_width=4))
        g2 = always_redraw(lambda: a2.plot(cur, x_range=[0, max(tt.get_value(), 0.01)], color=C3, stroke_width=4))
        self.add(g1, g2, flow_d, sg)
        self.caption("Empty capacitor: current starts at 10 V/1 kΩ = 10 mA.", wait=1.2)
        self.play(tt.animate.set_value(2.0), run_time=2.0, rate_func=linear)
        m1 = VGroup(DashedLine(a1.c2p(2, 0), a1.c2p(2, vc(2)), color=GREY_A), DashedLine(a1.c2p(0, vc(2)), a1.c2p(2, vc(2)), color=GREY_A),
                    T("6.3 V", 22, C2).next_to(a1.c2p(2, vc(2)), UR, buff=0.05))
        m2 = VGroup(DashedLine(a2.c2p(2, 0), a2.c2p(2, cur(2)), color=GREY_A),
                    T("3.7 mA", 22, C3).next_to(a2.c2p(2, cur(2)), UR, buff=0.05))
        self.play(FadeIn(m1), FadeIn(m2))
        self.caption("After τ = RC = 2 s: V_C is 63% of 10 V.", color=HI, wait=1.0)
        self.caption("Charge piles up, V_C rises, so I falls.", wait=0.2)
        self.play(tt.animate.set_value(10.0), run_time=4.0, rate_func=linear)
        self.caption("Full: V_C = 10 V, I = 0. It acts like a gap.", color=C2, wait=1.5)
        self.ending("Is your capacitor just connected or fully charged?")
