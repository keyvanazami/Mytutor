import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-shm-energy",
    "title": "Energy in simple harmonic motion",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 7: Oscillations",
    "ced_topics": ["7.4"],
    "concept": "In a spring-block oscillator the total energy E = ½kA² stays constant: it is all spring potential energy at the turning points and all kinetic energy at equilibrium, where the speed is greatest",
    "description": "A 1 kg block on a 100 N/m spring slides back and forth with amplitude 0.2 m on a frictionless floor. Under it, the energy-position graph shows the parabola U = ½kx² and a flat line E = 2 J; a vertical marker under the block splits E into its U part and its K part, matching live bars on the right. At the ends U = 2 J and K = 0; at x = 0, K = 2 J and the speed is its maximum √(2E/m) = 2 m/s.",
    "tags": ["energy in SHM", "spring potential energy", "one half k x squared", "maximum speed at equilibrium", "turning points", "total energy one half k A squared", "kinetic and potential energy oscillator", "energy vs position graph", "spring block oscillator"],
    "aliases": ["where is the speed greatest in SHM", "how do I find max speed of a spring oscillator", "what does the energy graph of SHM look like"],
    "example": "k = 100 N/m, A = 0.2 m, m = 1 kg: E = 2 J, v_max = 2 m/s",
}


class MechShmEnergy(BoardScene):
    def construct(self):
        self.title("Energy sloshes between U and K")
        k, A, m = 100, 0.2, 1.0
        E = 0.5 * k * A * A
        ax, _ = board_axes((-0.25, 0.25, 0.1), (0, 2.5, 1), x_len=6.6, y_len=2.6, numbers=False, x_label="", y_label="")
        ax.move_to([-1.6, -1.15, 0])
        xc = lambda x: ax.c2p(x, 0)[0]
        xl = VGroup(*[T(f"{v:g}", 20, GREY_A).next_to(ax.c2p(v, 0), DOWN, buff=0.1) for v in (-0.2, 0, 0.2)],
                    T("x (m)", 22, GREY_A).next_to(ax.x_axis.get_end(), DOWN, buff=0.1))
        yl = T("energy (J)", 22, GREY_A).next_to(ax.y_axis.get_end(), RIGHT, buff=0.15)
        wall_x = xc(-0.25) - 0.1
        floor = Line([wall_x, 1.25, 0], [xc(0.25) + 0.6, 1.25, 0], color=GREY_B, stroke_width=3)
        wall = Line([wall_x, 1.25, 0], [wall_x, 2.6, 0], color=GREY_B, stroke_width=4)
        t = ValueTracker(0)
        w = np.sqrt(k / m)
        xnow = lambda: A * np.cos(w * t.get_value())
        blk = always_redraw(lambda: block(0.8, 0.6, "1 kg", C1, 22).move_to([xc(xnow()), 1.55, 0]))
        spr = always_redraw(lambda: spring([wall_x, 1.55, 0], [xc(xnow()) - 0.4, 1.55, 0], coils=8, width=0.18))
        U = ax.plot(lambda x: 0.5 * k * x * x, x_range=[-0.2, 0.2], color=C1, stroke_width=4)
        Eline = DashedLine(ax.c2p(-0.22, E), ax.c2p(0.22, E), color=HI, stroke_width=3)
        lab = VGroup(T("U = ½kx²", 24, C1).next_to(ax.c2p(0.2, 2.0), RIGHT, buff=0.1),
                     T("E = 2 J", 24, HI).next_to(ax.c2p(-0.2, E), UP, buff=0.12))
        self.play(Create(floor), Create(wall), FadeIn(spr), FadeIn(blk), run_time=0.8)
        self.play(Create(ax), FadeIn(xl), FadeIn(yl), Create(U), Create(Eline), FadeIn(lab), run_time=1.2)

        def split():
            x = xnow()
            u = 0.5 * k * x * x
            return VGroup(Line(ax.c2p(x, 0), ax.c2p(x, u), color=C1, stroke_width=7),
                          Line(ax.c2p(x, u), ax.c2p(x, E), color=C2, stroke_width=7),
                          DashedLine([xc(x), 1.2, 0], ax.c2p(x, E), color=GREY_D, stroke_width=1.5))

        mk = always_redraw(split)
        base_y, sc = -2.4, 2.4 / E

        def bars():
            x = xnow()
            u = 0.5 * k * x * x
            g = VGroup()
            for i, (nm, val, col) in enumerate((("U", u, C1), ("K", E - u, C2), ("E", E, HI))):
                h = max(val * sc, 0.001)
                cx = 3.6 + i * 1.1
                g.add(Rectangle(width=0.7, height=h, stroke_width=0, fill_color=col, fill_opacity=0.8).move_to([cx, base_y + h / 2, 0]),
                      T(nm, 24, col).move_to([cx, base_y + 2.4 + 0.35, 0]))
            return g

        br = always_redraw(bars)
        self.add(mk, br)
        self.caption("At the ends: all spring energy, U = ½kA² = 2 J.", wait=1.4)
        self.play(t.animate.set_value(2 * np.pi / w * 1.25), run_time=4.0, rate_func=linear)
        self.caption("At x = 0: all kinetic, K = 2 J, fastest point.", wait=0.8)
        panel = T("½(1)v² = 2  →  v_max = 2 m/s", SMALL, C2).move_to([4.3, 1.9, 0])
        fit_width(panel, 4.4)
        self.play(Write(panel))
        self.wait(0.8)
        self.play(t.animate.set_value(2 * np.pi / w * 3.0), run_time=4.0, rate_func=linear)
        self.caption("U + K stays 2 J at every position.", wait=1.6)
        self.ending("Where is your oscillator: at an end or the middle?")
