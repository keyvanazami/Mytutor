import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-angular-momentum-skater",
    "title": "Conservation of angular momentum: the spinning skater",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 6: Energy and Momentum of Rotating Systems",
    "ced_topics": ["6.3", "6.4"],
    "concept": "With no external torque the angular momentum L = Iω of a system stays constant, so pulling mass toward the axis lowers I and raises ω; rotational kinetic energy is not conserved because the skater does work pulling in",
    "description": "A skater seen from above spins at 2 rad/s with arms out (I = 4.0 kg·m²). As the arms pull in, I drops to 1.6 kg·m² and the spin speeds up to 5 rad/s while the readout of L = Iω stays at 8 kg·m²/s. The kinetic energy readout climbs from ½(4)(2²) = 8 J to ½(1.6)(5²) = 20 J, the extra coming from the work of the skater's muscles.",
    "tags": ["conservation of angular momentum", "L = I omega", "figure skater spin", "pull arms in spin faster", "rotational inertia decreases", "no external torque", "rotational kinetic energy", "angular velocity", "angular momentum"],
    "aliases": ["why does a skater spin faster when pulling in arms", "is rotational kinetic energy conserved when a skater pulls in", "how do I use L = I omega"],
    "example": "I = 4.0 → 1.6 kg·m², ω = 2 → 5 rad/s, L = 8 kg·m²/s throughout, K = 8 J → 20 J",
}


class MechAngularMomentumSkater(BoardScene):
    def construct(self):
        self.title("Pull in, spin faster")
        C = np.array([-2.6, 0.0, 0])
        Iv = ValueTracker(4.0)          # kg·m²
        ang = ValueTracker(0.0)

        def arm_len():  # screen reach of the hands, shrinking with I
            return 0.6 + 1.6 * (Iv.get_value() - 1.6) / 2.4

        def omega():
            return 8.0 / Iv.get_value()

        def body():
            a = ang.get_value()
            u = np.array([np.cos(a), np.sin(a), 0])
            r = 0.55 + arm_len()
            g = VGroup(Line(C - u * r, C + u * r, color=C1, stroke_width=8),
                       Dot(C + u * r, color=C3, radius=0.2), Dot(C - u * r, color=C3, radius=0.2),
                       Circle(radius=0.5, color=CHALK, stroke_width=3).set_fill(GREY_D, 1).move_to(C),
                       Dot(C + 0.3 * np.array([-np.sin(a), np.cos(a), 0]), color=HI, radius=0.08))
            return g

        sk = always_redraw(body)
        sk.add_updater(lambda m, dt: ang.increment_value(omega() * dt * 0.9))
        ring = DashedVMobject(Circle(radius=2.75, color=GREY_D, stroke_width=2).move_to(C), num_dashes=40)
        self.add(ring, sk)
        readout = always_redraw(lambda: side_panel(
            T(f"I = {Iv.get_value():.1f} kg·m²", SMALL, C1),
            T(f"ω = {omega():.1f} rad/s", SMALL, C3),
            T(f"L = Iω = {Iv.get_value() * omega():.0f} kg·m²/s", SMALL, HI),
            T(f"K = ½Iω² = {0.5 * Iv.get_value() * omega() ** 2:.0f} J", SMALL, C2),
            center_x=4.1, width=4.8, top=1.9, buff=0.35))
        self.add(readout)
        self.caption("Arms out: I = 4.0 kg·m², spinning at 2 rad/s.", wait=2.0)
        self.caption("No outside torque, so L = Iω cannot change.", wait=1.2)
        self.play(Iv.animate.set_value(1.6), run_time=2.6, rate_func=smooth)
        self.caption("Arms in: I = 1.6, so ω jumps to 8 / 1.6 = 5 rad/s.", wait=2.2)
        self.caption("K rises 8 J → 20 J: the arms did work pulling in.", wait=2.0)
        self.play(Iv.animate.set_value(4.0), run_time=2.2, rate_func=smooth)
        self.caption("Arms back out: she slows down to 2 rad/s again.", wait=1.4)
        self.ending("Is there an outside torque on your spinning system?")
