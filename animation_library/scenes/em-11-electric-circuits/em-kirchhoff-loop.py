import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-kirchhoff-loop",
    "title": "Kirchhoff's loop rule: walking the potential around a circuit",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 11: Electric Circuits",
    "ced_topics": ["11.6"],
    "concept": "Going around any closed loop, the changes in electric potential add to zero (conservation of energy): a battery from − to + is +E, a resistor crossed with the current is −IR",
    "description": "A dot walks around a loop with a 12 V battery and resistors of 2 Ω and 4 Ω carrying 2 A, while a graph of potential versus position is drawn: it jumps up 12 V across the battery, drops 4 V across the 2 Ω resistor, drops 8 V across the 4 Ω resistor and returns to 0 V at the start, so +12 − 4 − 8 = 0.",
    "tags": ["Kirchhoff's loop rule", "sum of potential differences is zero", "loop rule sign convention", "voltage drop across resistor IR", "battery emf", "conservation of energy in circuits", "potential around a circuit", "series circuit", "electric potential graph circuit"],
    "aliases": ["how do I use the loop rule", "what sign does a resistor get in the loop rule", "why do voltages around a loop add to zero"],
    "example": "12 V battery, R₁ = 2 Ω and R₂ = 4 Ω in series, I = 2 A: +12 − 4 − 8 = 0",
}


def wire(*pts):
    return VMobject(color=GREY_A, stroke_width=4).set_points_as_corners([np.array(p, dtype=float) for p in pts])


def Vof(s):
    """Potential (V) at loop position s in [0, 4]: left side up, top right, right side down, bottom left."""
    if s < 0.42:
        return 0.0
    if s < 0.58:
        return 12 * (s - 0.42) / 0.16
    if s < 1.3:
        return 12.0
    if s < 1.7:
        return 12 - 4 * (s - 1.3) / 0.4
    if s < 2.3:
        return 8.0
    if s < 2.7:
        return 8 - 8 * (s - 2.3) / 0.4
    return 0.0


class EmKirchhoffLoop(BoardScene):
    def construct(self):
        self.title("Kirchhoff's loop rule")
        L, Rt, B, Tp = -6.0, -1.6, -1.8, 1.8
        W, H = Rt - L, Tp - B
        bm, bp = B + 0.42 * H, B + 0.58 * H
        r1a, r1b = L + 0.3 * W, L + 0.7 * W
        r2a, r2b = Tp - 0.3 * H, Tp - 0.7 * H
        circ = VGroup(
            wire([L, B, 0], [L, bm, 0]), wire([L, bp, 0], [L, Tp, 0], [r1a, Tp, 0]),
            Line([L - 0.22, bm, 0], [L + 0.22, bm, 0], color=CHALK, stroke_width=7),
            Line([L - 0.45, bp, 0], [L + 0.45, bp, 0], color=CHALK, stroke_width=4),
            spring([r1a, Tp, 0], [r1b, Tp, 0], coils=4, width=0.2, color=CHALK),
            wire([r1b, Tp, 0], [Rt, Tp, 0], [Rt, r2a, 0]),
            spring([Rt, r2a, 0], [Rt, r2b, 0], coils=4, width=0.2, color=CHALK),
            wire([Rt, r2b, 0], [Rt, B, 0], [L, B, 0]),
        )
        labs = VGroup(T("12 V", SMALL).move_to([L + 0.95, (bm + bp) / 2, 0]), T("R₁ = 2 Ω", SMALL).move_to([(r1a + r1b) / 2, Tp + 0.45, 0]),
                      T("R₂ = 4 Ω", SMALL).move_to([Rt - 1.15, (r2a + r2b) / 2, 0]), T("I = 2 A", SMALL, C2).move_to([(L + Rt) / 2, B + 0.5, 0]))
        self.play(Create(circ), FadeIn(labs), run_time=1.4)
        corners = [np.array([L, B, 0]), np.array([L, Tp, 0]), np.array([Rt, Tp, 0]), np.array([Rt, B, 0]), np.array([L, B, 0])]

        def pos(s):
            k = min(int(s), 3)
            return corners[k] + (corners[k + 1] - corners[k]) * (s - k)

        ax, ex = board_axes((0, 4, 1), (0, 12, 4), x_len=5.2, y_len=3.6, numbers=False, x_label="around loop", y_label="V", size=20)
        VGroup(ax, ex).move_to([3.0, -0.5, 0])
        nums = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(0, v), LEFT, buff=0.12) for v in (4, 8, 12)])
        grid = VGroup(*[DashedLine(ax.c2p(0, v), ax.c2p(4, v), color=GREY_D, stroke_width=1) for v in (4, 8, 12)])
        self.play(Create(ax), FadeIn(ex), FadeIn(nums), FadeIn(grid), run_time=0.8)
        st = ValueTracker(0.0)
        walker = always_redraw(lambda: Dot(pos(st.get_value()), color=HI, radius=0.13))

        def trace():
            s = st.get_value()
            if s < 0.02:
                return VMobject()
            xs = np.linspace(0, s, max(int(s * 60), 2))
            return VMobject(color=HI, stroke_width=5).set_points_as_corners([ax.c2p(x, Vof(x)) for x in xs])

        self.add(walker, always_redraw(trace))
        self.caption("Walk around the loop, tracking the potential.", wait=0.4)
        self.play(st.animate.set_value(1.0), run_time=1.6, rate_func=linear)
        b1 = T("+12", SMALL, C2).next_to(ax.c2p(0.9, 12), UP, buff=0.12)
        self.play(Write(b1))
        self.caption("Across the battery from − to +: +12 V.", color=C2, wait=0.8)
        self.play(st.animate.set_value(2.0), run_time=1.4, rate_func=linear)
        b2 = T("−4", SMALL, C3).next_to(ax.c2p(1.5, 10), UR, buff=0.1)
        self.play(Write(b2))
        self.caption("Through R₁ with the current: −IR = −4 V.", color=C3, wait=0.8)
        self.play(st.animate.set_value(3.0), run_time=1.4, rate_func=linear)
        b3 = T("−8", SMALL, C3).next_to(ax.c2p(2.5, 4), RIGHT, buff=0.15)
        self.play(Write(b3))
        self.caption("Through R₂: −(2 A)(4 Ω) = −8 V.", color=C3, wait=0.8)
        self.play(st.animate.set_value(4.0), run_time=1.2, rate_func=linear)
        tot = T("+12 − 4 − 8 = 0", MID, HI).move_to([3.0, 2.45, 0])
        self.play(Write(tot))
        self.caption("Back at the start: the changes add to zero.", color=HI, wait=1.6)
        self.ending("Pick a loop in your circuit: what are its ΔV's?")
