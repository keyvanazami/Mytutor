import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-field-of-wire",
    "title": "Magnetic field around a current-carrying wire",
    "courses": ["AP Physics 2"],
    "unit": "Phys 12: Magnetism and Electromagnetism",
    "ced_topics": ["12.3"],
    "concept": "A long straight current makes magnetic field lines that circle the wire (right-hand rule: thumb along I, fingers curl along B), with strength B = μ₀I/(2πr) that halves when the distance doubles",
    "description": "Compass needles around a wire all point north until a 10 A current comes out of the page; then they swing to lie along circles around the wire. Counterclockwise field circles appear at 2, 4 and 6 cm with arrows that get shorter farther out, and a panel lists B = μ₀I/(2πr) = 1.0 × 10⁻⁴, 5.0 × 10⁻⁵ and 3.3 × 10⁻⁵ T. The current is reversed into the page and every arrow and needle flips to clockwise.",
    "tags": ["magnetic field of a wire", "right-hand rule current", "B = μ0 I / 2πr", "field lines circles", "current out of page", "compass near a wire", "Oersted", "field decreases with distance", "current into the page", "magnetic field direction"],
    "aliases": ["which way does the magnetic field go around a wire", "how strong is the magnetic field near a wire", "why does a compass move near a current"],
    "example": "I = 10 A: B = 1.0 × 10⁻⁴ T at 2 cm, 5.0 × 10⁻⁵ T at 4 cm, 3.3 × 10⁻⁵ T at 6 cm",
}


def needle(p, ang):
    d = np.array([np.cos(ang), np.sin(ang), 0]) * 0.3
    return VGroup(Line(p, p + d, color=RED, stroke_width=6), Line(p, p - d, color=GREY_A, stroke_width=6),
                  Dot(p, radius=0.04, color=CHALK))


class P2FieldOfWire(BoardScene):
    def construct(self):
        self.title("Field around a wire")
        c = np.array([-3.0, 0.0, 0])
        sgn = ValueTracker(0)  # 0 = no current, +1 out of page, -1 into page
        wire = always_redraw(lambda: VGroup(Circle(radius=0.3, color=C3, stroke_width=4).set_fill(BOARD, 1).move_to(c),
                                            Dot(c, radius=0.09, color=C3) if sgn.get_value() > 0.5 else
                                            (T("×", 30, C3).move_to(c) if sgn.get_value() < -0.5 else VGroup())))
        self.play(FadeIn(wire), run_time=0.5)
        cps = [c + r * np.array([np.cos(a), np.sin(a), 0]) for r, a in [(1.2, 0.3), (1.2, 2.4), (1.2, 4.3), (2.4, 1.2), (2.4, 3.5), (2.4, 5.4)]]
        mix = ValueTracker(0.0)

        def needles():
            g = VGroup()
            for p in cps:
                d = p - c
                tang = np.arctan2(d[1], d[0]) + (PI / 2 if sgn.get_value() >= 0 else -PI / 2)
                north = PI / 2
                diff = (tang - north + PI) % TAU - PI
                g.add(needle(p, north + mix.get_value() * diff))
            return g
        nd = always_redraw(needles)
        self.play(FadeIn(nd))
        self.caption("No current: every compass points north.", wait=1.0)
        self.play(sgn.animate.set_value(1), run_time=0.1)
        il = T("I = 10 A out of page", SMALL, C3).move_to([3.9, -1.6, 0])
        self.play(mix.animate.set_value(1), FadeIn(il), run_time=1.5)
        self.caption("Current on: needles line up in circles.", wait=0.6)

        def ring(rr, L, s):
            g = VGroup(Circle(radius=rr, color=C1, stroke_width=2).move_to(c))
            for a in np.arange(0, TAU, TAU / 4) + PI / 4:
                p = c + rr * np.array([np.cos(a), np.sin(a), 0])
                t = s * np.array([-np.sin(a), np.cos(a), 0])
                g.add(Arrow(p - t * L / 2, p + t * L / 2, buff=0, color=C1, stroke_width=5, max_tip_length_to_length_ratio=0.35))
            return g
        rings = VGroup(ring(0.8, 0.9, 1), ring(1.6, 0.45, 1), ring(2.4, 0.3, 1))
        self.play(LaggedStart(*[Create(r) for r in rings], lag_ratio=0.3), run_time=1.5)
        self.caption("Right hand: thumb along I, fingers curl with B.", color=C1, wait=1.0)
        panel = side_panel(T("B = μ₀I / (2πr)", MID, HI), T("2 cm:  1.0 × 10⁻⁴ T", SMALL, C1),
                           T("4 cm:  5.0 × 10⁻⁵ T", SMALL, C1), T("6 cm:  3.3 × 10⁻⁵ T", SMALL, C1),
                           center_x=3.9, width=4.8, top=2.4, buff=0.35)
        self.play(Write(panel), run_time=1.5)
        self.caption("Twice as far: half the field.", wait=1.4)
        rings2 = VGroup(ring(0.8, 0.9, -1), ring(1.6, 0.45, -1), ring(2.4, 0.3, -1))
        il2 = T("I = 10 A into page", SMALL, C3).move_to(il)
        self.play(sgn.animate.set_value(-1), ReplacementTransform(rings, rings2), ReplacementTransform(il, il2), run_time=1.2)
        self.caption("Reverse the current: B circles the other way.", color=C3, wait=1.4)
        self.ending("Point your thumb along your current: which way is B?")
