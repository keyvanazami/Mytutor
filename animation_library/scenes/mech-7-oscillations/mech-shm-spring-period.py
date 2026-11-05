import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-shm-spring-period",
    "title": "Simple harmonic motion of a mass on a spring",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 7: Oscillations",
    "ced_topics": ["7.1", "7.2", "7.3"],
    "concept": "A mass on a spring feels a restoring force −kx, so it oscillates sinusoidally about equilibrium with period T = 2π√(m/k), which depends on the mass and the spring but not on the amplitude",
    "description": "A 2 kg block hangs on a 20 N/m spring and bobs up and down; its height is traced against time beside it as a cosine curve with period T = 2π√(2/20) ≈ 2.0 s. The restoring force arrow always points back to equilibrium and is biggest at the ends. Then the mass is made four times larger (8 kg) and the new trace has double the period, about 4.0 s.",
    "tags": ["simple harmonic motion", "mass on a spring", "period of a spring", "T = 2 pi root m over k", "restoring force", "oscillation", "amplitude", "position vs time sinusoid", "Hooke's law", "SHM graph"],
    "aliases": ["what is the period of a mass on a spring", "does amplitude change the period", "what happens to the period if the mass is quadrupled"],
    "example": "m = 2 kg, k = 20 N/m: T ≈ 2.0 s; m = 8 kg: T ≈ 4.0 s",
}


class MechShmSpringPeriod(BoardScene):
    def construct(self):
        self.title("Mass on a spring")
        A = 1.1
        X = -5.2
        ceil = Line([X - 0.8, 2.75, 0], [X + 0.8, 2.75, 0], color=GREY_B, stroke_width=4)
        ax, ex = board_axes((0, 4, 1), (-1, 1, 1), x_len=6.4, y_len=2 * A, x_label="t (s)", y_label="", numbers=False, size=20)
        ax.move_to([-0.2, 0, 0], aligned_edge=ORIGIN)
        ax.shift(np.array([-0.2, 0, 0]) - ax.c2p(2, 0) * np.array([1, 0, 0]) + np.array([0, -ax.c2p(2, 0)[1], 0]))
        ex = VGroup(*[T(str(n), 20, GREY_A).next_to(ax.c2p(n, 0), DOWN, buff=0.12) for n in (1, 2, 3, 4)],
                    T("t (s)", 22, GREY_A).next_to(ax.x_axis.get_end(), RIGHT, buff=0.1))
        eq = DashedLine([X - 0.8, 0, 0], ax.c2p(0, 0), color=GREY_D, stroke_width=2)
        t = ValueTracker(0)
        T1 = 2 * np.pi * np.sqrt(2 / 20)
        Tp = ValueTracker(T1)

        def ypos():
            return A * np.cos(2 * np.pi * t.get_value() / Tp.get_value())

        mass_lab = ValueTracker(2)
        blk = always_redraw(lambda: block(0.9, 0.7, f"{mass_lab.get_value():.0f} kg", C1, 24).move_to([X, ypos(), 0]))
        spr = always_redraw(lambda: spring([X, 2.75, 0], [X, ypos() + 0.35, 0], coils=9, width=0.22))
        force = always_redraw(lambda: vec([X + 0.75, ypos(), 0], [X + 0.75, ypos() - 0.9 * ypos() / A, 0], C3, stroke_width=6)
                              if abs(ypos()) > 0.12 else VGroup())
        self.play(Create(ceil), FadeIn(spr), FadeIn(blk), Create(ax), FadeIn(ex), Create(eq), run_time=1.0)
        panel = side_panel(T("T = 2π√(m/k)", SMALL, HI), T("2 kg, 20 N/m", SMALL, C2), T("T ≈ 2.0 s", SMALL, C2),
                           center_x=5.1, width=2.9, top=2.6, buff=0.25)
        self.play(Write(panel[0]))
        self.add(force)
        self.caption("Restoring force always points back to the middle.", wait=0.2)
        trace = always_redraw(lambda: ax.plot(lambda s: A * np.cos(2 * np.pi * s / T1) / A, x_range=[0, min(t.get_value(), 4)],
                                              color=C2, stroke_width=4) if t.get_value() > 0.02 else VGroup())
        link_ = always_redraw(lambda: DashedLine([X + 0.5, ypos(), 0], ax.c2p(min(t.get_value(), 4), ypos() / A), color=GREY_A, stroke_width=1.5))
        self.add(trace, link_)
        self.play(t.animate.set_value(4 * T1 / 2.0), run_time=4.0, rate_func=linear)
        self.play(Write(panel[1:]))
        self.caption("Height vs time is a cosine curve: T ≈ 2.0 s.", wait=1.4)
        self.remove(trace, link_)
        keep = ax.plot(lambda s: np.cos(2 * np.pi * s / T1), x_range=[0, 4], color=C2, stroke_width=4)
        self.add(keep)
        t.set_value(0)
        self.play(mass_lab.animate.set_value(8), Tp.animate.set_value(2 * T1), run_time=0.6)
        p2 = side_panel(T("8 kg: 4× mass", SMALL, C3), T("T ≈ 4.0 s", SMALL, C3), center_x=5.1, width=2.9, top=-0.5, buff=0.25)
        self.play(Write(p2))
        T2 = 2 * T1
        trace2 = always_redraw(lambda: ax.plot(lambda s: np.cos(2 * np.pi * s / T2), x_range=[0, min(t.get_value(), 4)],
                                               color=C3, stroke_width=4) if t.get_value() > 0.02 else VGroup())
        self.add(trace2)
        self.caption("Four times the mass: twice the period.", wait=0.2)
        self.play(t.animate.set_value(4 * T1 / 2.0), run_time=4.0, rate_func=linear)
        self.caption("Period depends on m and k, not on amplitude.", wait=1.6)
        self.ending("What are m and k in your oscillator?")
