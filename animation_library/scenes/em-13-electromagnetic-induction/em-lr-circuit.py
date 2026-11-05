import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-lr-circuit",
    "title": "Current growth in an LR circuit",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 13: Electromagnetic Induction",
    "ced_topics": ["13.4", "13.5"],
    "concept": "An inductor opposes changes in current with emf −L dI/dt, so when a switch closes the current in an LR circuit rises as I = (E/R)(1 − e^(−t/τ)) with τ = L/R, while the inductor's back emf decays from E to zero",
    "description": "A switch closes on a 12 V battery, 6 Ω resistor and 3 H inductor. The I(t) graph starts at zero and rises toward E/R = 2 A while a bar for the inductor's back emf starts at the full 12 V and shrinks; dashed guides at t = τ = L/R = 0.5 s show I = 1.26 A (63%), and after a few τ the inductor acts like a plain wire.",
    "tags": ["LR circuit", "RL circuit", "inductor", "time constant L/R", "inductance back emf", "I = (E/R)(1 - e^(-t/tau))", "inductor opposes change in current", "current growth exponential", "inductor acts like wire long time"],
    "aliases": ["what does an inductor do when the switch closes", "what is the time constant of an RL circuit", "why is the current zero at first with an inductor"],
    "example": "E = 12 V, R = 6 Ω, L = 3 H: τ = 0.5 s, final current 2 A",
}


def wire(*pts):
    return VMobject(color=GREY_A, stroke_width=4).set_points_as_corners([np.array(p, dtype=float) for p in pts])


class EmLrCircuit(BoardScene):
    def construct(self):
        self.title("Current in an LR circuit")
        L, Rt, B, Tp = -6.3, -2.6, -1.7, 1.6
        circ = VGroup(
            wire([L, B, 0], [L, -0.15, 0]), wire([L, 0.15, 0], [L, Tp, 0], [L + 0.5, Tp, 0]),
            Line([L - 0.2, -0.15, 0], [L + 0.2, -0.15, 0], color=CHALK, stroke_width=6),
            Line([L - 0.4, 0.15, 0], [L + 0.4, 0.15, 0], color=CHALK, stroke_width=4),
            wire([L + 1.2, Tp, 0], [L + 1.5, Tp, 0]),
            spring([L + 1.5, Tp, 0], [L + 2.8, Tp, 0], coils=4, width=0.2, color=CHALK),
            wire([L + 2.8, Tp, 0], [Rt, Tp, 0], [Rt, 0.7, 0]),
            VGroup(*[Arc(radius=0.175, start_angle=PI / 2, angle=-PI, color=CHALK, stroke_width=4).move_arc_center_to([Rt, 0.525 - 0.35 * k, 0]) for k in range(4)]),
            wire([Rt, -0.7, 0], [Rt, B, 0], [L, B, 0]),
        )
        sw = Line([L + 0.5, Tp, 0], [L + 1.2, Tp, 0], color=HI, stroke_width=5).rotate(0.6, about_point=[L + 0.5, Tp, 0])
        labs = VGroup(T("12 V", SMALL).move_to([L + 0.95, 0, 0]), T("6 Ω", SMALL).move_to([L + 2.15, Tp + 0.45, 0]),
                      T("3 H", SMALL).move_to([Rt - 0.8, 0, 0]))
        self.play(Create(circ), Create(sw), FadeIn(labs), run_time=1.4)
        ax, ex = board_axes((0, 2, 0.5), (0, 2.5, 1), x_len=5.0, y_len=3.4, x_label="t (s)", y_label="I (A)", size=20)
        VGroup(ax, ex).move_to([2.3, -0.6, 0])
        cap = DashedLine(ax.c2p(0, 2), ax.c2p(2, 2), color=GREY_A, stroke_width=2)
        capl = T("E/R = 2 A", 22, GREY_A).next_to(ax.c2p(1.2, 2), UP, buff=0.1)
        self.play(Create(ax), FadeIn(ex), Create(cap), FadeIn(capl), run_time=0.8)
        # back-emf meter
        mb = Rectangle(width=0.5, height=3.0, stroke_color=GREY_B, stroke_width=2).move_to([6.0, -0.9, 0])
        ml = T("back emf", SMALL, C4).next_to(mb, UP, buff=0.12)
        self.play(Create(mb), Write(ml))
        self.play(Rotate(sw, -0.6, about_point=[L + 0.5, Tp, 0]))
        tt = ValueTracker(0.0)
        I = lambda t: 2 * (1 - np.exp(-t / 0.5))

        def curve():
            t = tt.get_value()
            if t < 0.01:
                return VMobject()
            return ax.plot(I, x_range=[0, t], color=HI, stroke_width=5)

        def meter():
            e = 12 * np.exp(-tt.get_value() / 0.5)
            h = max(3.0 * e / 12, 0.001)
            return VGroup(Rectangle(width=0.5, height=h, stroke_width=0, fill_color=C4, fill_opacity=0.8).move_to(mb.get_bottom(), aligned_edge=DOWN),
                          T(f"{e:.1f} V", 22, C4).next_to(mb, DOWN, buff=0.12))

        def readout():
            t = tt.get_value()
            return T(f"t = {t:.2f} s    I = {I(t):.2f} A", SMALL, HI).move_to([2.3, 2.45, 0])

        self.add(always_redraw(curve), always_redraw(meter), always_redraw(readout))
        self.caption("At t = 0 the inductor blocks the jump: I = 0.", wait=0.6)
        self.caption("Its back emf L dI/dt starts at the full 12 V.", color=C4, wait=0.6)
        self.play(tt.animate.set_value(0.5), run_time=2.0, rate_func=linear)
        g = dashed_to_axes(ax, 0.5, I(0.5))
        gl = T("63%", SMALL, HI).next_to(ax.c2p(0.5, I(0.5)), UL, buff=0.08)
        self.play(Create(g), Write(gl))
        self.caption("After τ = L/R = 0.5 s: I = 63% of 2 A ≈ 1.26 A.", color=HI, wait=0.8)
        self.caption("As I levels off, dI/dt and the back emf shrink.", color=C4, wait=0.2)
        self.play(tt.animate.set_value(2.0), run_time=2.6, rate_func=linear)
        self.caption("Long time: the inductor is just a wire, I = E/R.", wait=1.4)
        self.ending("What are L and R, so what is τ, in your circuit?")
