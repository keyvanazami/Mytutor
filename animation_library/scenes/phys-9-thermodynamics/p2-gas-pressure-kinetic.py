import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-gas-pressure-kinetic",
    "title": "Gas pressure from molecular collisions (ideal gas law)",
    "courses": ["AP Physics 2"],
    "unit": "Phys 9: Thermodynamics",
    "ced_topics": ["9.1", "9.2"],
    "concept": "Pressure is the average force per area from molecules hitting the walls; heating a gas makes molecules faster, so at fixed volume the pressure rises in proportion to absolute temperature (PV = nRT)",
    "description": "Molecules bounce around a sealed box while a pressure gauge reads 100 kPa at 300 K. The gas is heated to 600 K: the molecules speed up, hit the walls harder and more often, and the gauge climbs to 200 kPa. A panel shows PV = nRT and P/T staying constant at fixed V.",
    "tags": ["kinetic theory", "gas pressure", "ideal gas law", "PV = nRT", "temperature and molecular speed", "average kinetic energy", "absolute temperature kelvin", "collisions with walls", "constant volume heating", "Gay-Lussac law"],
    "aliases": ["why does pressure increase when a gas is heated", "what causes gas pressure", "how do molecules make pressure"],
    "example": "sealed rigid box, 300 K at 100 kPa heated to 600 K gives 200 kPa",
}


class P2GasPressureKinetic(BoardScene):
    def construct(self):
        self.title("Gas pressure and temperature")
        L, R, B, Tp = -6.0, -1.0, -2.4, 2.4
        walls = Rectangle(width=R - L, height=Tp - B, color=GREY_A, stroke_width=5).move_to([(L + R) / 2, (B + Tp) / 2, 0])
        self.play(Create(walls), run_time=0.7)
        rng = np.random.default_rng(3)
        speed = ValueTracker(1.6)
        hits = ValueTracker(0)
        mols = VGroup()
        for _ in range(22):
            d = Dot([rng.uniform(L + 0.3, R - 0.3), rng.uniform(B + 0.3, Tp - 0.3), 0], radius=0.09, color=C1)
            ang = rng.uniform(0, TAU)
            d.dirv = np.array([np.cos(ang), np.sin(ang), 0])
            mols.add(d)

        def move(m, dt):
            for d in m:
                p = d.get_center() + d.dirv * speed.get_value() * dt
                if p[0] < L + 0.1 or p[0] > R - 0.1:
                    d.dirv[0] *= -1
                    hits.increment_value(1)
                if p[1] < B + 0.1 or p[1] > Tp - 0.1:
                    d.dirv[1] *= -1
                    hits.increment_value(1)
                p[0] = np.clip(p[0], L + 0.1, R - 0.1)
                p[1] = np.clip(p[1], B + 0.1, Tp - 0.1)
                d.move_to(p)
        mols.add_updater(move)
        self.add(mols)
        # pressure gauge: a bar
        temp = ValueTracker(300)
        gx = 0.4
        frame = Rectangle(width=0.6, height=4.0, color=GREY_B).move_to([gx, 0.0, 0])
        fill = always_redraw(lambda: Rectangle(width=0.5, height=max(0.01, 1.6 * temp.get_value() / 300),
                                               stroke_width=0, fill_color=C3, fill_opacity=0.8)
                             .align_to(frame, DOWN).shift(UP * 0.05).set_x(gx))
        plab = always_redraw(lambda: T(f"P = {100 * temp.get_value() / 300:.0f} kPa", SMALL, C3).next_to(frame, UP, buff=0.12).set_x(gx + 0.6))
        tlab = always_redraw(lambda: T(f"T = {temp.get_value():.0f} K", SMALL, C4).next_to(frame, DOWN, buff=0.12).set_x(gx + 0.4))
        self.play(Create(frame), FadeIn(fill), FadeIn(plab), FadeIn(tlab), run_time=0.8)
        self.caption("Each hit on a wall pushes on it.", wait=1.6)
        self.caption("Pressure = average force of all hits ÷ area.", wait=1.6)
        heat = VGroup(*[T("~", BIG, C3).move_to([x, B - 0.25, 0]) for x in np.linspace(L + 0.6, R - 0.6, 5)])
        self.play(FadeIn(heat), run_time=0.4)
        self.play(temp.animate.set_value(600), speed.animate.set_value(1.6 * np.sqrt(2)), run_time=2.5)
        self.caption("Double the kelvin temperature: faster molecules.", wait=1.4)
        self.caption("Harder and more frequent hits: P doubles.", color=C3, wait=1.4)
        panel = side_panel(T("PV = nRT", MID, HI), T("V fixed:  P ∝ T", SMALL), T("100 kPa / 300 K", SMALL, C1),
                           T("= 200 kPa / 600 K", SMALL, C1), T("T must be in kelvin", SMALL, C4),
                           center_x=4.4, width=4.0, top=2.5)
        self.play(Write(panel), run_time=1.5)
        self.caption("Temperature measures average molecular KE.", wait=1.6)
        self.ending("What stays fixed in your gas problem: V, P, or T?")
