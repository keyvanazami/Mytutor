import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-rc-charging",
    "title": "Charging a capacitor through a resistor (RC time constant)",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 11: Electric Circuits",
    "ced_topics": ["11.8"],
    "concept": "In a charging RC circuit the current starts at E/R and decays while the capacitor's charge rises as q = Qmax(1 − e^(−t/RC)); after one time constant τ = RC the charge is 63% of Qmax",
    "description": "A switch closes on a 10 V battery, 2 kΩ resistor and 500 μF capacitor. Charges pile up on the capacitor plates while the current arrow shrinks from 5 mA; the q(t) graph rises toward Qmax = CE = 5 mC, with dashed guides at t = τ = 1 s showing q = 3.2 mC (63%), and the readout shows I = 1.8 mA there.",
    "tags": ["RC circuit charging", "time constant tau = RC", "capacitor charging curve", "q = Q(1 - e^(-t/RC))", "exponential approach", "63 percent", "current decays in RC circuit", "initial current E/R", "capacitor as open circuit long time"],
    "aliases": ["what is the time constant of an RC circuit", "how does the charge on a capacitor change while charging", "why does the current drop as the capacitor charges"],
    "example": "E = 10 V, R = 2 kΩ, C = 500 μF: τ = 1 s, I₀ = 5 mA, Qmax = 5 mC",
}


def wire(*pts):
    return VMobject(color=GREY_A, stroke_width=4).set_points_as_corners([np.array(p, dtype=float) for p in pts])


class EmRcCharging(BoardScene):
    def construct(self):
        self.title("Charging an RC circuit")
        L, Rt, B, Tp = -6.3, -2.6, -1.7, 1.6
        circ = VGroup(
            wire([L, B, 0], [L, -0.15, 0]), wire([L, 0.15, 0], [L, Tp, 0], [L + 0.5, Tp, 0]),
            Line([L - 0.2, -0.15, 0], [L + 0.2, -0.15, 0], color=CHALK, stroke_width=6),
            Line([L - 0.4, 0.15, 0], [L + 0.4, 0.15, 0], color=CHALK, stroke_width=4),
            wire([L + 1.2, Tp, 0], [L + 1.5, Tp, 0]),
            spring([L + 1.5, Tp, 0], [L + 2.8, Tp, 0], coils=4, width=0.2, color=CHALK),
            wire([L + 2.8, Tp, 0], [Rt, Tp, 0], [Rt, 0.13, 0]),
            Line([Rt - 0.5, 0.13, 0], [Rt + 0.5, 0.13, 0], color=CHALK, stroke_width=6),
            Line([Rt - 0.5, -0.13, 0], [Rt + 0.5, -0.13, 0], color=CHALK, stroke_width=6),
            wire([Rt, -0.13, 0], [Rt, B, 0], [L, B, 0]),
        )
        sw = Line([L + 0.5, Tp, 0], [L + 1.2, Tp, 0], color=HI, stroke_width=5).rotate(0.6, about_point=[L + 0.5, Tp, 0])
        labs = VGroup(T("10 V", SMALL).move_to([L + 0.95, 0, 0]), T("2 kΩ", SMALL).move_to([L + 2.15, Tp + 0.45, 0]),
                      T("500 μF", SMALL).move_to([Rt - 1.25, 0, 0]))
        self.play(Create(circ), Create(sw), FadeIn(labs), run_time=1.4)
        ax, ex = board_axes((0, 4, 1), (0, 6, 1), x_len=5.4, y_len=3.6, x_label="t (s)", y_label="q (mC)", size=20)
        VGroup(ax, ex).move_to([2.9, -0.55, 0])
        cap = DashedLine(ax.c2p(0, 5), ax.c2p(4, 5), color=GREY_A, stroke_width=2)
        capl = T("Qmax = CE", 22, GREY_A).next_to(ax.c2p(2.4, 5), UP, buff=0.1)
        self.play(Create(ax), FadeIn(ex), Create(cap), FadeIn(capl), run_time=0.8)
        self.play(Rotate(sw, -0.6, about_point=[L + 0.5, Tp, 0]))
        tt = ValueTracker(0.0)
        q = lambda t: 5 * (1 - np.exp(-t))

        def charges():
            n = int(round(q(tt.get_value()) / 5 * 6))
            xs = np.linspace(Rt - 0.4, Rt + 0.4, 6)[:n]
            return VGroup(*[T("+", 22, C3).move_to([x, 0.38, 0]) for x in xs],
                          *[T("−", 22, C1).move_to([x, -0.38, 0]) for x in xs])

        def iarrow():
            i = np.exp(-tt.get_value())
            p = np.array([-4.45, B + 0.4, 0])
            g = VGroup(T("I", SMALL, C2).move_to(p + DOWN * 0.0 + RIGHT * 1.0))
            if i > 0.05:
                g.add(Arrow(p + RIGHT * 0.7 * i, p - RIGHT * 0.7 * i, buff=0, color=C2, stroke_width=6, max_tip_length_to_length_ratio=0.3))
            return g

        def curve():
            t = tt.get_value()
            if t < 0.02:
                return VMobject()
            return ax.plot(q, x_range=[0, t], color=HI, stroke_width=5)

        def readout():
            t = tt.get_value()
            return T(f"t = {t:.1f} s    I = {5 * np.exp(-t):.1f} mA", SMALL, C2).move_to([2.9, 2.45, 0])

        self.add(always_redraw(charges), always_redraw(iarrow), always_redraw(curve), always_redraw(readout))
        self.caption("Empty capacitor at first: I = E/R = 5 mA.", color=C2, wait=1.0)
        self.play(tt.animate.set_value(1.0), run_time=2.2, rate_func=linear)
        guide = dashed_to_axes(ax, 1, q(1))
        g63 = T("63%", SMALL, HI).next_to(ax.c2p(1, q(1)), UL, buff=0.08)
        self.play(Create(guide), Write(g63))
        self.caption("After τ = RC = 1 s: q = 63% of Qmax = 3.2 mC.", color=HI, wait=1.2)
        self.caption("Charge builds, V_C rises, so the current falls.", wait=0.2)
        self.play(tt.animate.set_value(4.0), run_time=3.0, rate_func=linear)
        self.caption("q = Qmax(1 − e^(−t/RC)), with Qmax = CE = 5 mC.", wait=1.4)
        self.ending("What are R and C, so what is τ, in your circuit?")
