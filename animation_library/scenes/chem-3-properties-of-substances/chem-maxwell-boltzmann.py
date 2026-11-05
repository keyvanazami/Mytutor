import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-maxwell-boltzmann",
    "title": "Kinetic molecular theory: the Maxwell-Boltzmann distribution",
    "courses": ["AP Chemistry"],
    "unit": "Chem 3: Properties of Substances and Mixtures",
    "ced_topics": ["3.5"],
    "concept": "Gas molecules have a spread of speeds; raising the temperature raises the average kinetic energy, so the Maxwell-Boltzmann curve shifts right and flattens while its area (the number of molecules) stays the same, and many more molecules exceed a high speed",
    "description": "N₂ molecules bounce in a box while the speed distribution at 300 K (peak near 420 m/s) is drawn; heating to 900 K speeds the molecules up and redraws a lower, wider curve peaking near 730 m/s; the area beyond 1000 m/s is shaded for both curves, much larger at 900 K.",
    "tags": ["maxwell-boltzmann distribution", "kinetic molecular theory", "molecular speed", "temperature and kinetic energy", "average kinetic energy", "speed distribution", "gas particles", "fraction of molecules", "higher temperature curve", "KMT"],
    "aliases": ["what happens to the maxwell boltzmann curve when temperature increases", "why does the curve flatten at higher temperature", "how temperature relates to molecular speed"],
    "example": "N₂ at 300 K (most probable ≈ 420 m/s) vs 900 K (≈ 730 m/s)",
}

M, R = 0.028, 8.314


def mb(v, T_):
    a = M / (2 * R * T_)
    return 4 / np.sqrt(np.pi) * a ** 1.5 * v * v * np.exp(-a * v * v) * 1000


class ChemMaxwellBoltzmann(BoardScene):
    def construct(self):
        self.title("Molecular speeds and temperature")
        ax = Axes(x_range=[0, 1600, 400], y_range=[0, 2.4, 1], x_length=7.0, y_length=4.2,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.18},
                  y_axis_config={"include_ticks": False})
        ax.move_to([-2.7, 0.0, 0])
        xn = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(v, 0), DOWN, buff=0.12) for v in (400, 800, 1200)])
        xl = T("speed (m/s)", 24, GREY_A).next_to(ax.c2p(1200, 0), DOWN, buff=0.5).shift(RIGHT * 0.6)
        yl = T("fraction of molecules", 24, GREY_A).next_to(ax.y_axis.get_end(), RIGHT, buff=0.15)
        self.play(Create(ax), FadeIn(xn), FadeIn(xl), FadeIn(yl), run_time=0.9)

        box_c = np.array([4.4, 0.2, 0])
        bx = Square(side_length=3.2, color=GREY_B, stroke_width=3).move_to(box_c)
        bl = T("N₂ gas", 26, GREY_A).next_to(bx, UP, buff=0.12)
        rng = np.random.default_rng(3)
        dots = VGroup()
        for _ in range(16):
            d = Dot(box_c + np.array([rng.uniform(-1.4, 1.4), rng.uniform(-1.4, 1.4), 0]), radius=0.09, color=C1)
            sp = rng.choice([0.5, 0.8, 1.0, 1.0, 1.2, 1.5, 2.2])
            ang = rng.uniform(0, TAU)
            d.vel = sp * np.array([np.cos(ang), np.sin(ang), 0])
            dots.add(d)
        self.speed = 1.0

        def move(group, dt):
            for d in group:
                p = d.get_center() + d.vel * dt * self.speed
                for k in (0, 1):
                    lo, hi = box_c[k] - 1.5, box_c[k] + 1.5
                    if p[k] < lo or p[k] > hi:
                        d.vel[k] *= -1
                        p[k] = min(max(p[k], lo), hi)
                d.move_to(p)
        self.play(Create(bx), FadeIn(bl), FadeIn(dots), run_time=0.6)
        dots.add_updater(move)
        c1 = ax.plot(lambda v: mb(v, 300), x_range=[0, 1600], color=C1, stroke_width=4)
        l1 = T("300 K", 26, C1).move_to(ax.c2p(780, 1.95))
        self.play(Create(c1), FadeIn(l1), run_time=1.6)
        self.caption("A spread of speeds: most near the peak, a few fast.", wait=1.2)
        c2 = ax.plot(lambda v: mb(v, 900), x_range=[0, 1600], color=C3, stroke_width=4)
        l2 = T("900 K", 26, C3).move_to(ax.c2p(1320, 0.95))
        self.speed = 1.75
        self.play(dots.animate.set_color(C3), run_time=0.4)
        self.play(TransformFromCopy(c1, c2), FadeIn(l2), run_time=1.6)
        self.caption("Hotter: higher average KE, the peak shifts right.", wait=1.2)
        self.caption("Same molecules, same area: the curve flattens.", wait=1.0)
        a1 = ax.get_area(c1, x_range=[1000, 1600], color=C1, opacity=0.6)
        a2 = ax.get_area(c2, x_range=[1000, 1600], color=C3, opacity=0.35)
        line = DashedLine(ax.c2p(1000, 0), ax.c2p(1000, 1.6), color=HI, stroke_width=3)
        self.play(Create(line), FadeIn(a2), FadeIn(a1), run_time=1)
        self.caption("Far more molecules beat 1000 m/s at 900 K.", wait=1.6)
        self.ending("Which temperature in your problem has more fast molecules?")
        dots.clear_updaters()
