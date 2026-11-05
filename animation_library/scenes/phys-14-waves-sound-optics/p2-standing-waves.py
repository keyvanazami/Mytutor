import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-standing-waves",
    "title": "Standing waves on a string: superposition and harmonics",
    "courses": ["AP Physics 2"],
    "unit": "Phys 14: Waves, Sound, and Physical Optics",
    "ced_topics": ["14.6"],
    "concept": "Two identical waves traveling in opposite directions superpose into a standing wave with fixed nodes and antinodes; on a string fixed at both ends only whole numbers of half wavelengths fit, so λn = 2L/n and fn = nv/(2L)",
    "description": "On a 1.2 m string, a right-moving wave and a left-moving wave (faint) add point by point into a bright standing wave that only swells and shrinks. Nodes (N) and antinodes (A) are marked. The string then switches between the first, second and third harmonics while a panel updates λ = 2L/n and f = nv/(2L) with v = 60 m/s: 2.4 m and 25 Hz, 1.2 m and 50 Hz, 0.8 m and 75 Hz.",
    "tags": ["standing waves", "superposition", "nodes and antinodes", "harmonics", "fundamental frequency", "string fixed at both ends", "λ = 2L/n", "interference of waves", "resonance on a string", "wave speed frequency wavelength"],
    "aliases": ["how do standing waves form", "how do I find the frequency of a harmonic on a string", "what are nodes and antinodes"],
    "example": "L = 1.2 m, v = 60 m/s: harmonics 25, 50, 75 Hz",
}


class P2StandingWaves(BoardScene):
    def construct(self):
        self.title("Standing waves on a string")
        x0, x1, y0 = -6.0, 1.0, 0.3
        Ls = x1 - x0
        clock = ValueTracker(0)
        clock.add_updater(lambda m, dt: m.increment_value(dt))
        self.add(clock)
        n = ValueTracker(2)
        comp = ValueTracker(1.0)  # opacity of the travelling components
        A = 0.55
        ends = VGroup(*[Line([x, y0 - 1.4, 0], [x, y0 + 1.4, 0], color=GREY_B, stroke_width=6) for x in (x0, x1)])

        def wave(kind):
            k = n.get_value() * PI / Ls
            w = 2.2 * n.get_value()
            t = clock.get_value()
            xs = np.linspace(x0, x1, 160)
            if kind == "r":
                ys = A * np.sin(k * (xs - x0) - w * t)
            elif kind == "l":
                ys = A * np.sin(k * (xs - x0) + w * t)
            else:
                ys = 2 * A * np.sin(k * (xs - x0)) * np.cos(w * t)
            col = {"r": C1, "l": C4, "s": HI}[kind]
            m = VMobject(color=col, stroke_width=3 if kind != "s" else 5).set_points_smoothly([[x, y0 + y, 0] for x, y in zip(xs, ys)])
            if kind != "s":
                m.set_stroke(opacity=comp.get_value())
            return m
        wr, wl = always_redraw(lambda: wave("r")), always_redraw(lambda: wave("l"))
        ws = always_redraw(lambda: wave("s"))
        self.play(FadeIn(ends), run_time=0.4)
        self.add(wr, wl)
        self.caption("Two equal waves travel in opposite directions.", wait=1.4)
        self.add(ws)
        self.caption("Add them point by point: a standing wave.", color=HI, wait=1.2)
        self.play(comp.animate.set_value(0), run_time=0.6)

        def marks():
            g = VGroup()
            m = int(round(n.get_value()))
            for i in range(m + 1):
                g.add(T("N", 22, C2).move_to([x0 + Ls * i / m, y0 - 1.65, 0]))
            for i in range(m):
                g.add(T("A", 22, C3).move_to([x0 + Ls * (i + 0.5) / m, y0 - 1.65, 0]))
            return g
        mk = always_redraw(marks)

        def panel():
            m = int(round(n.get_value()))
            return side_panel(T("L = 1.2 m, v = 60 m/s", SMALL, GREY_A), T(f"n = {m}", MID, HI),
                              T(f"λ = 2L/n = {2.4 / m:.1f} m", SMALL, C1), T(f"f = nv/2L = {25 * m} Hz", SMALL, C2),
                              center_x=4.3, width=4.4, top=2.3, buff=0.3)
        pn = always_redraw(panel)
        self.play(FadeIn(mk), FadeIn(pn))
        self.caption("Nodes never move; antinodes swing the most.", wait=1.4)
        self.play(n.animate.set_value(1), run_time=0.3)
        self.caption("Fundamental: half a wavelength fits, 25 Hz.", wait=1.6)
        self.play(n.animate.set_value(3), run_time=0.3)
        self.caption("Third harmonic: 3 half-waves, 75 Hz.", wait=1.6)
        self.ending("How many half wavelengths fit on your string?")
