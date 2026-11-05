import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-magnetic-force-moving-charge",
    "title": "Magnetic force on a moving charge: right-hand rule and circular motion",
    "courses": ["AP Physics 2"],
    "unit": "Phys 12: Magnetism and Electromagnetism",
    "ced_topics": ["12.2"],
    "concept": "A charge moving through a magnetic field feels F = qvB sinθ, perpendicular to both v and B (right-hand rule for positive charges); because the force is always perpendicular to the velocity it changes only direction, bending the charge into a circle",
    "description": "In a field pointing into the page (× marks) a + charge moves right; its force arrow points up, perpendicular to v. The charge curves counterclockwise around a circle with the force arrow always aimed at the center and the speed unchanged. A panel computes F = qvB = 2 μC × 500 m/s × 0.4 T = 4 × 10⁻⁴ N. A negative charge then circles the opposite way.",
    "tags": ["magnetic force on a moving charge", "right-hand rule", "F = qvB sin θ", "charged particle circular motion", "magnetic field into the page", "force perpendicular to velocity", "magnetic force does no work", "negative charge opposite direction", "cross product direction", "radius of circular path r = mv/qB"],
    "aliases": ["which way is the magnetic force on a moving charge", "why does a charge move in a circle in a magnetic field", "how do I use the right hand rule"],
    "example": "q = +2 μC, v = 500 m/s, B = 0.4 T into the page: F = 4 × 10⁻⁴ N",
}


class P2MagneticForceMovingCharge(BoardScene):
    def construct(self):
        self.title("Magnetic force on a moving charge")
        xs = VGroup(*[T("×", 26, GREY_B).move_to([x, y, 0]) for x in np.arange(-6.3, 0.6, 0.9) for y in np.arange(-2.4, 2.8, 0.85)])
        self.play(FadeIn(xs, lag_ratio=0.01), run_time=0.8)
        bl = T("B into page", SMALL, GREY_A).move_to([3.6, 2.5, 0])
        self.play(FadeIn(bl))
        c, R = np.array([-2.9, 0.2, 0]), 1.8
        th = ValueTracker(-PI / 2)
        sg = ValueTracker(1)

        def ch():
            a, s = th.get_value(), sg.get_value()
            p = c + R * np.array([np.cos(a), np.sin(a), 0])
            v = s * np.array([-np.sin(a), np.cos(a), 0])
            col = C3 if s > 0 else C1
            va = Arrow(p, p + 1.3 * v, buff=0, color=C2, stroke_width=6, max_tip_length_to_length_ratio=0.25)
            fa = Arrow(p, p + 1.0 * (c - p) / R, buff=0, color=HI, stroke_width=6, max_tip_length_to_length_ratio=0.3)
            dot = VGroup(Circle(radius=0.2, color=col).set_fill(col, 1), T("+" if s > 0 else "−", 26)).move_to(p)
            vl = T("v", SMALL, C2).move_to(p + 1.55 * v)
            fl = T("F", SMALL, HI).move_to(p + 1.25 * (c - p) / R + 0.25 * v)
            return VGroup(va, fa, dot, vl, fl)
        q = always_redraw(ch)
        self.play(FadeIn(q))
        self.caption("A + charge moves right through B into the page.", wait=1.0)
        self.caption("Right-hand rule: F is ⊥ to both v and B. Up!", color=HI, wait=1.2)
        trail = TracedPath(lambda: c + R * np.array([np.cos(th.get_value()), np.sin(th.get_value()), 0]),
                           stroke_color=GREY_A, stroke_width=2)
        self.add(trail)
        self.play(th.animate.set_value(PI), run_time=3, rate_func=linear)
        panel = side_panel(T("F = qvB sin θ", MID, HI), T("= (2 μC)(500 m/s)(0.4 T)", SMALL),
                           T("= 4 × 10⁻⁴ N", SMALL, HI), T("F ⊥ v: speed stays the same", SMALL, C2),
                           center_x=3.9, width=5.2, top=2.0, buff=0.3)
        self.caption("F always points to the center: a circle.", wait=0.2)
        self.play(th.animate.set_value(PI * 1.5), Write(panel), run_time=2.2, rate_func=linear)
        self.caption("F ⊥ v, so B does no work: speed is constant.", color=C2, wait=1.0)
        trail.clear_updaters()
        self.play(FadeOut(trail), run_time=0.3)
        th.set_value(PI / 2)
        sg.set_value(-1)
        self.wait(0.3)
        trail2 = TracedPath(lambda: c + R * np.array([np.cos(th.get_value()), np.sin(th.get_value()), 0]),
                            stroke_color=C1, stroke_width=2)
        self.add(trail2)
        self.caption("A negative charge curves the other way.", color=C1, wait=0.2)
        self.play(th.animate.set_value(-PI / 2), run_time=2.4, rate_func=linear)
        self.ending("Point v and B in your problem: which way is F?")
