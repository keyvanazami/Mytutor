import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-pendulum-period",
    "title": "Pendulum period depends on length, not mass",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 7: Oscillations",
    "ced_topics": ["7.2"],
    "concept": "For small swings a simple pendulum's period is T = 2π√(L/g): a longer string swings more slowly, while the bob's mass and the (small) amplitude make no difference",
    "description": "Three pendulums swing side by side: a 1 m pendulum with a light bob, a 1 m pendulum with a heavy bob, and a 0.25 m pendulum. The two 1 m pendulums stay exactly in step with T = 2π√(1/9.8) ≈ 2.0 s, whatever their mass. The 0.25 m pendulum, a quarter of the length, completes two swings for each of theirs, T ≈ 1.0 s.",
    "tags": ["simple pendulum", "pendulum period", "T = 2 pi root L over g", "period independent of mass", "small angle approximation", "length of pendulum", "oscillation frequency", "pendulum SHM", "swing period"],
    "aliases": ["does a heavier pendulum swing faster", "how does length change a pendulum's period", "what is the period of a simple pendulum"],
    "example": "L = 1 m: T ≈ 2.0 s for light or heavy bob; L = 0.25 m: T ≈ 1.0 s (g = 9.8 m/s²)",
}


class MechPendulumPeriod(BoardScene):
    def construct(self):
        self.title("What sets a pendulum's period?")
        top = 2.75
        sc = 4.6   # screen units per metre
        bar = Line([-6.3, top, 0], [1.4, top, 0], color=GREY_B, stroke_width=4)
        t = ValueTracker(0)
        th0 = 14 * DEGREES
        specs = [(-4.9, 1.0, 0.18, C1, "1 m, light"), (-2.0, 1.0, 0.32, C3, "1 m, heavy"), (0.4, 0.25, 0.18, C2, "0.25 m")]

        def pend(px, L, r, col):
            Tn = 2 * np.pi * np.sqrt(L / 9.8)

            def f():
                th = th0 * np.cos(2 * np.pi * t.get_value() / Tn)
                p0 = np.array([px, top, 0])
                p = p0 + L * sc * np.array([np.sin(th), -np.cos(th), 0])
                return VGroup(Line(p0, p, color=GREY_A, stroke_width=2), Dot(p, radius=r, color=col))
            return always_redraw(f)

        ps = [pend(px, L, r, c) for px, L, r, c, _ in specs]
        labs = VGroup(*[T(n, 24, c).move_to([px, top - L * sc - 0.7, 0]) for px, L, r, c, n in specs])
        self.play(Create(bar), *[FadeIn(p) for p in ps], FadeIn(labs), run_time=1.0)
        panel = side_panel(T("T = 2π√(L/g)", MID, HI), T("no mass in it!", SMALL, C3),
                           center_x=4.6, width=3.6, top=2.4, buff=0.3)
        self.play(Write(panel))
        self.caption("Same length, different mass: watch them.", wait=0.2)
        self.play(t.animate.set_value(4.0), run_time=4.0, rate_func=linear)
        self.caption("Light and heavy stay in step: T ≈ 2.0 s.", wait=1.0)
        p2 = side_panel(T("L = 1 m → 2.0 s", SMALL, C1), T("L = 0.25 m → 1.0 s", SMALL, C2),
                        center_x=4.6, width=3.6, top=0.6, buff=0.3)
        self.play(Write(p2))
        self.caption("A quarter of the length: half the period.", wait=0.2)
        self.play(t.animate.set_value(8.0), run_time=4.0, rate_func=linear)
        self.caption("Only L and g matter (for small swings).", wait=1.6)
        self.ending("What length and g does your pendulum have?")
