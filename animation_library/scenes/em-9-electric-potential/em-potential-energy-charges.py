import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-potential-energy-charges",
    "title": "Electric potential energy and closest approach of two charges",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 9: Electric Potential",
    "ced_topics": ["9.1", "9.3"],
    "concept": "Two point charges store U = kq₁q₂/r; when only electric forces act, K + U stays constant, so a charge fired at a like charge slows as U rises and stops where U equals the total energy",
    "description": "A +2 μC charge moves toward a fixed +4 μC charge starting 0.9 m away with 0.10 J of kinetic energy. Energy bars show U = kqQ/r growing from 0.08 J while K shrinks and the total stays at 0.18 J; the velocity arrow shrinks to zero at r = 0.4 m, where U = 0.18 J, and the charge is pushed back out.",
    "tags": ["electric potential energy", "U = k q1 q2 / r", "conservation of energy charges", "closest approach", "kinetic energy and potential energy bars", "like charges repel", "energy bar chart", "two point charges", "work by electric force"],
    "aliases": ["how close does the charge get", "how do I use energy conservation with charges", "what is the potential energy of two charges"],
    "example": "q = +2 μC, Q = +4 μC (kqQ = 0.072 J·m), start r = 0.9 m with K = 0.10 J; stops at r = 0.4 m",
}

KQQ, TOT = 0.072, 0.18


class EmPotentialEnergyCharges(BoardScene):
    def construct(self):
        self.title("Potential energy of two charges")
        x0, y0, sc = -5.6, 0.6, 5.0
        Qm = VGroup(Circle(radius=0.32, color=C3, fill_opacity=0.85), T("+", MID, BOARD)).move_to([x0, y0, 0])
        Ql = T("Q = +4 μC (fixed)", SMALL, C3).next_to(Qm, DOWN, buff=0.25).shift(RIGHT * 0.9)
        track = DashedLine([x0, y0 - 0.45, 0], [x0 + 5.2, y0 - 0.45, 0], color=GREY_B, stroke_width=2)
        self.play(FadeIn(Qm), Write(Ql), Create(track))
        rt = ValueTracker(0.9)
        qm = always_redraw(lambda: VGroup(Circle(radius=0.24, color=C1, fill_opacity=0.85), T("+", SMALL, BOARD))
                           .move_to([x0 + sc * rt.get_value(), y0, 0]))

        def varrow():
            r = rt.get_value()
            K = max(TOT - KQQ / r, 0)
            p = np.array([x0 + sc * r, y0 + 0.55, 0])
            L = 1.6 * np.sqrt(K / 0.10)
            if L < 0.08:
                return VMobject()
            return Arrow(p, p + LEFT * L * self._dir, buff=0, color=C1, stroke_width=6, max_tip_length_to_length_ratio=0.3)

        self._dir = 1
        ql = T("q = +2 μC", SMALL, C1).move_to([x0 + sc * 0.9, y0 - 0.9, 0])
        self.play(FadeIn(qm), Write(ql))
        va = always_redraw(varrow)
        self.add(va)
        # energy bars
        base = np.array([3.3, -2.2, 0])
        hs = 18.0

        def bars():
            r = rt.get_value()
            U = KQQ / r
            K = max(TOT - U, 0)
            g = VGroup()
            for i, (val, col, name) in enumerate(((K, C1, "K"), (U, C3, "U"))):
                x = base[0] + i * 1.6
                h = max(val * hs, 0.001)
                g.add(Rectangle(width=1.0, height=h, stroke_width=0, fill_color=col, fill_opacity=0.8)
                      .move_to([x, base[1] + h / 2, 0]))
                g.add(T(name, MID, col).move_to([x, base[1] - 0.35, 0]))
                g.add(T(f"{val:.2f} J", 22, col).move_to([x, base[1] + h + 0.25, 0]))
            g.add(T(f"r = {r:.2f} m", SMALL, CHALK).move_to([base[0] + 0.8, 2.55, 0]))
            return g

        tot = DashedLine(base + [-0.7, TOT * hs, 0], base + [2.3, TOT * hs, 0], color=HI, stroke_width=3)
        totl = T("total 0.18 J", 22, HI).next_to(tot, LEFT, buff=0.1)
        B = always_redraw(bars)
        floor = Line(base + LEFT * 0.7, base + RIGHT * 2.3, color=GREY_B, stroke_width=2)
        self.play(FadeIn(B), Create(floor), Create(tot), Write(totl))
        self.caption("U = kqQ / r; at 0.9 m, U = 0.08 J and K = 0.10 J.", wait=1.2)
        self.play(rt.animate.set_value(0.4), run_time=3.5, rate_func=rate_functions.ease_out_sine)
        self.caption("Closer: U grows, K shrinks, K + U stays 0.18 J.", wait=1.0)
        self.caption("It stops where U = 0.18 J: r = 0.072 / 0.18 = 0.4 m.", color=HI, wait=1.4)
        self._dir = -1
        self.play(rt.animate.set_value(0.85), run_time=2.0, rate_func=rate_functions.ease_in_sine)
        self.caption("Then the repulsion pushes it back out.", wait=1.2)
        self.ending("Where is K zero in your problem, and what is U there?")
