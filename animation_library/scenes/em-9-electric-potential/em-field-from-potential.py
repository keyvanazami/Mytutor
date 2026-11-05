import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-field-from-potential",
    "title": "Electric field from a potential graph: E = −dV/dx",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 9: Electric Potential",
    "ced_topics": ["9.2"],
    "concept": "The electric field component along x is the negative slope of the potential, Ex = −dV/dx, so E points toward lower potential and is zero where V is flat",
    "description": "A piecewise-linear V(x) graph rises 8 V over 2 m, stays flat, then falls 12 V over 2 m. A dot slides along it while the E(x) graph is drawn underneath: −4 V/m on the rising part, 0 on the flat part and +6 V/m on the falling part, and a small arrow always points downhill toward lower V.",
    "tags": ["E = -dV/dx", "electric field from potential", "slope of V versus x graph", "potential gradient", "field points to lower potential", "equipotential", "V versus x graph", "E versus x graph", "negative slope"],
    "aliases": ["how do I get E from a V graph", "why is there a minus sign in E = -dV/dx", "which way does the field point"],
    "example": "V rises 0 → 8 V on 0-2 m, flat on 2-4 m, falls 8 → −4 V on 4-6 m; E = −4, 0, +6 V/m",
}


def V(x):
    if x <= 2:
        return 4 * x
    if x <= 4:
        return 8
    return 8 - 6 * (x - 4)


def E(x):
    return -4 if x < 2 else (0 if x < 4 else 6)


class EmFieldFromPotential(BoardScene):
    def construct(self):
        self.title("E is minus the slope of V")
        axV, exV = board_axes((0, 6, 1), (-4, 8, 4), x_len=7.6, y_len=2.3, x_label="x (m)", y_label="V (V)", size=18)
        VGroup(axV, exV).move_to([-1.6, 1.45, 0])
        axE, exE = board_axes((0, 6, 1), (-6, 6, 6), x_len=7.6, y_len=2.0, x_label="x (m)", y_label="E (V/m)", size=18)
        VGroup(axE, exE).move_to([-1.6, -1.55, 0])
        axE.shift(RIGHT * (axV.c2p(0, 0)[0] - axE.c2p(0, 0)[0]))
        self.play(Create(axV), FadeIn(exV), run_time=0.8)
        vg = VMobject(color=C1, stroke_width=5).set_points_as_corners([axV.c2p(x, V(x)) for x in (0, 2, 4, 6)])
        self.play(Create(vg), run_time=1.2)
        self.caption("V(x): the potential along a line.", color=C1, wait=0.6)
        self.play(Create(axE), FadeIn(exE), run_time=0.8)
        xt = ValueTracker(0.01)
        dot = always_redraw(lambda: Dot(axV.c2p(xt.get_value(), V(xt.get_value())), color=HI, radius=0.1))

        def downhill():
            x = xt.get_value()
            p = axV.c2p(x, V(x)) + UP * 0.45
            e = E(x)
            if e == 0:
                return VMobject()
            return Arrow(p, p + RIGHT * 0.7 * np.sign(e), buff=0, color=C3, stroke_width=6, max_tip_length_to_length_ratio=0.35)

        def egraph():
            x = xt.get_value()
            g = VGroup()
            for a, b in ((0, 2), (2, 4), (4, 6)):
                if x > a:
                    g.add(Line(axE.c2p(a, E(a)), axE.c2p(min(x, b), E(a)), color=C3, stroke_width=6))
            return g

        def readout():
            x = xt.get_value()
            sl = -E(x)
            return VGroup(T(f"slope = {sl:+.0f} V/m" if sl else "slope = 0", SMALL, C1),
                          T(f"E = {E(x):+.0f} V/m" if E(x) else "E = 0", SMALL, C3)).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([5.0, 0.3, 0])

        law = T("E = −dV/dx", MID, HI).move_to([5.0, 1.9, 0])
        self.play(Write(law))
        A, G, R = always_redraw(downhill), always_redraw(egraph), always_redraw(readout)
        self.add(dot, A, G, R)
        self.play(xt.animate.set_value(1.9), run_time=2.0, rate_func=linear)
        self.caption("V rises 4 V per m, so E = −4 V/m: it points −x.", color=C3, wait=1.0)
        self.play(xt.animate.set_value(3.9), run_time=1.6, rate_func=linear)
        self.caption("Flat V: zero slope, so E = 0.", wait=1.0)
        self.play(xt.animate.set_value(5.95), run_time=1.6, rate_func=linear)
        self.caption("V falls 6 V per m, so E = +6 V/m.", color=C3, wait=1.0)
        self.caption("E always points downhill, toward lower V.", color=HI, wait=1.6)
        self.ending("What is the slope of V where your charge sits?")
