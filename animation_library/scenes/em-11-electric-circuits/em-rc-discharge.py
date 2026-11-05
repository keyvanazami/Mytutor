import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-rc-discharge",
    "title": "Discharging a capacitor through a resistor",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 11: Electric Circuits",
    "ced_topics": ["11.8"],
    "concept": "A capacitor discharging through a resistor loses charge exponentially, q = Q₀e^(−t/RC): less charge means less voltage and so less current, and after each time constant 37% of the charge remains",
    "description": "A 1000 μF capacitor charged to 12 V (12 mC) discharges through 3 kΩ. Plus and minus signs disappear from its plates while a current arrow starting at 4 mA shrinks; the q(t) graph falls from 12 mC, with guides at t = τ = 3 s (4.4 mC, 37% left) and at t = 6 s (1.6 mC).",
    "tags": ["RC discharge", "capacitor discharging", "q = Q0 e^(-t/RC)", "time constant", "37 percent remaining", "exponential decay circuit", "current in discharging capacitor", "initial current V0/R", "half-life RC ln 2"],
    "aliases": ["how fast does a capacitor discharge", "what fraction is left after one time constant", "why does discharge current decrease"],
    "example": "C = 1000 μF at 12 V (Q₀ = 12 mC), R = 3 kΩ: τ = 3 s, I₀ = 4 mA",
}


def wire(*pts):
    return VMobject(color=GREY_A, stroke_width=4).set_points_as_corners([np.array(p, dtype=float) for p in pts])


class EmRcDischarge(BoardScene):
    def construct(self):
        self.title("Discharging a capacitor")
        L, Rt, B, Tp = -6.0, -2.6, -1.6, 1.6
        circ = VGroup(
            wire([L, B, 0], [L, -0.13, 0]), wire([L, 0.13, 0], [L, Tp, 0], [L + 0.6, Tp, 0]),
            Line([L - 0.5, 0.13, 0], [L + 0.5, 0.13, 0], color=CHALK, stroke_width=6),
            Line([L - 0.5, -0.13, 0], [L + 0.5, -0.13, 0], color=CHALK, stroke_width=6),
            wire([L + 1.3, Tp, 0], [Rt, Tp, 0], [Rt, 0.7, 0]),
            spring([Rt, 0.7, 0], [Rt, -0.7, 0], coils=4, width=0.2, color=CHALK),
            wire([Rt, -0.7, 0], [Rt, B, 0], [L, B, 0]),
        )
        sw = Line([L + 0.6, Tp, 0], [L + 1.3, Tp, 0], color=HI, stroke_width=5).rotate(0.6, about_point=[L + 0.6, Tp, 0])
        labs = VGroup(T("1000 μF", SMALL).move_to([L + 1.35, 0.0, 0]), T("3 kΩ", SMALL).move_to([Rt + 0.85, 0, 0]))
        self.play(Create(circ), Create(sw), FadeIn(labs), run_time=1.4)
        ax, ex = board_axes((0, 9, 3), (0, 12, 4), x_len=5.4, y_len=3.6, x_label="t (s)", y_label="q (mC)", size=20)
        VGroup(ax, ex).move_to([2.9, -0.55, 0])
        self.play(Create(ax), FadeIn(ex), run_time=0.8)
        tt = ValueTracker(0.0)
        q = lambda t: 12 * np.exp(-t / 3)

        def charges():
            n = int(round(q(tt.get_value()) / 12 * 6))
            xs = np.linspace(L - 0.4, L + 0.4, 6)[:n]
            return VGroup(*[T("+", 22, C3).move_to([x, 0.38, 0]) for x in xs],
                          *[T("−", 22, C1).move_to([x, -0.38, 0]) for x in xs])

        def iarrow():
            i = np.exp(-tt.get_value() / 3)
            p = np.array([-4.3, Tp - 0.45, 0])
            g = VGroup(T("I", SMALL, C2).move_to(p + DOWN * 0.45))
            if i > 0.05:
                g.add(Arrow(p - RIGHT * 0.7 * i, p + RIGHT * 0.7 * i, buff=0, color=C2, stroke_width=6, max_tip_length_to_length_ratio=0.3))
            return g

        def curve():
            t = tt.get_value()
            if t < 0.02:
                return VMobject()
            return ax.plot(q, x_range=[0, t], color=HI, stroke_width=5)

        def readout():
            t = tt.get_value()
            return T(f"t = {t:.1f} s    I = {4 * np.exp(-t / 3):.1f} mA", SMALL, C2).move_to([2.9, 2.45, 0])

        ch = always_redraw(charges)
        self.add(ch)
        self.caption("Charged to 12 V: Q₀ = CV = 12 mC.", wait=0.6)
        self.play(Rotate(sw, -0.6, about_point=[L + 0.6, Tp, 0]))
        self.add(always_redraw(iarrow), always_redraw(curve), always_redraw(readout))
        self.caption("Close the switch: I₀ = V₀/R = 12 V / 3 kΩ = 4 mA.", color=C2, wait=1.0)
        self.play(tt.animate.set_value(3.0), run_time=2.4, rate_func=linear)
        g1 = dashed_to_axes(ax, 3, q(3))
        l1 = T("37% left", SMALL, HI).next_to(ax.c2p(3, q(3)), UR, buff=0.1)
        self.play(Create(g1), Write(l1))
        self.caption("After τ = RC = 3 s: 37% left, 4.4 mC.", color=HI, wait=1.0)
        self.caption("Less charge → less voltage → less current.", wait=0.2)
        self.play(tt.animate.set_value(9.0), run_time=3.0, rate_func=linear)
        self.caption("q = Q₀ e^(−t/RC): each τ leaves 37% of before.", color=HI, wait=1.4)
        self.ending("How many time constants pass in your problem?")
