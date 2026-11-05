import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-faraday-flux-loop",
    "title": "Faraday's law: a loop moving through a magnetic field",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 13: Electromagnetic Induction",
    "ced_topics": ["13.1", "13.2"],
    "concept": "Faraday's law ε = −dΦ_B/dt: an emf is induced only while the magnetic flux through a loop changes, and by Lenz's law the induced current makes a field that opposes that change",
    "description": "A square loop moves at constant speed through a region of magnetic field into the page. The flux graph ramps up while the loop enters, is flat while it is fully inside and ramps down as it leaves; the emf graph (minus the slope) is a negative constant, then zero, then positive. The induced current arrow is counterclockwise while entering, absent inside and clockwise while leaving.",
    "tags": ["Faraday's law", "induced emf", "changing magnetic flux", "emf = -dPhi/dt", "Lenz's law", "induced current direction", "flux versus time graph", "loop entering magnetic field", "magnetic flux B A"],
    "aliases": ["when is there an induced emf", "why is there no current when the loop is fully inside the field", "which way does the induced current go"],
    "example": "0.2 m square loop at 2 m/s into B = 0.5 T: Φmax = 0.02 Wb, |ε| = BLv = 0.2 V while entering or leaving",
}


class EmFaradayFluxLoop(BoardScene):
    def construct(self):
        self.title("Faraday's law: changing flux")
        s = 1.25          # screen units per 0.1 m
        fx0, fx1 = -2.0, 0.5   # field region (2 loop widths)
        yc = 1.35
        region = Rectangle(width=fx1 - fx0, height=2.6, stroke_color=C1, stroke_width=2, fill_color=C1, fill_opacity=0.08).move_to([(fx0 + fx1) / 2, yc, 0])
        xs = VGroup()
        for x in np.arange(fx0 + 0.3, fx1 - 0.1, 0.5):
            for y in np.arange(yc - 1.0, yc + 1.1, 0.5):
                d = 0.1
                xs.add(VGroup(Line([x - d, y - d, 0], [x + d, y + d, 0]), Line([x - d, y + d, 0], [x + d, y - d, 0])).set_color(C1).set_stroke(width=3))
        blab = VGroup(T("B = 0.5 T", SMALL, C1), T("into page", SMALL, C1)).arrange(DOWN, buff=0.12).move_to([-5.4, yc, 0])
        self.play(FadeIn(region), FadeIn(xs), Write(blab), run_time=1.0)
        # t in "loop widths": loop right edge at fx0 + (t-0.5)*s ... enters during t in [0.5,1.5]
        tt = ValueTracker(0.0)
        T_END = 4.0

        def xr(t):
            return fx0 + (t - 0.5) * s

        def overlap(t):
            r = xr(t)
            l = r - s
            return max(0.0, min(r, fx1) - max(l, fx0)) / s

        def phi(t):
            return overlap(t)

        def emf(t):
            h = 1e-3
            return -(phi(t + h) - phi(t - h)) / (2 * h)

        def loop():
            t = tt.get_value()
            r = xr(t)
            sq = Square(side_length=s, color=C3, stroke_width=6).move_to([r - s / 2, yc, 0])
            g = VGroup(sq)
            e = emf(t)
            if abs(e) > 0.1:
                arc = Arc(radius=0.36, start_angle=-PI / 2, angle=(1.5 * PI if e < 0 else -1.5 * PI), color=HI, stroke_width=5)
                arc.add_tip(tip_length=0.18)
                arc.move_arc_center_to(sq.get_center())
                g.add(arc, T("I", 24, HI).move_to(sq.get_center()))
            return g

        top = (0.5, 1.8)  # graph y center
        axP, exP = board_axes((0, 4, 1), (0, 1.2, 1), x_len=5.0, y_len=1.5, numbers=False, x_label="t", y_label="Φ", size=22)
        VGroup(axP, exP).move_to([-3.3, -1.75, 0])
        axE, exE = board_axes((0, 4, 1), (-1.2, 1.2, 1), x_len=5.0, y_len=1.6, numbers=False, x_label="t", y_label="ε", size=22)
        VGroup(axE, exE).move_to([3.0, -1.75, 0])
        self.play(Create(axP), FadeIn(exP), Create(axE), FadeIn(exE), run_time=0.8)
        LP = always_redraw(loop)
        self.add(LP)

        def trace(ax, f, col):
            def mk():
                t = tt.get_value()
                if t < 0.02:
                    return VMobject()
                xs_ = np.linspace(0, t, max(int(t * 80), 2))
                return VMobject(color=col, stroke_width=5).set_points_as_corners([ax.c2p(x, f(x)) for x in xs_])
            return always_redraw(mk)

        self.add(trace(axP, phi, C1), trace(axE, lambda t: 0.9 * emf(t), C3))
        self.caption("A loop slides through B at constant speed.", wait=0.2)
        self.play(tt.animate.set_value(1.5), run_time=2.4, rate_func=linear)
        self.caption("Entering: flux grows, so ε = −dΦ/dt ≠ 0.", color=C3, wait=0.6)
        self.caption("Lenz: current is counterclockwise, making B out.", color=HI, wait=0.8)
        self.play(tt.animate.set_value(2.5), run_time=1.6, rate_func=linear)
        self.caption("Fully inside: Φ is constant, so ε = 0.", wait=0.8)
        self.play(tt.animate.set_value(T_END), run_time=2.4, rate_func=linear)
        self.caption("Leaving: flux drops, current flips to clockwise.", color=HI, wait=1.0)
        self.caption("0.5 T, 0.2 m loop at 2 m/s: |ε| = BLv = 0.2 V.", wait=1.4)
        self.ending("Is the flux through your loop changing, and how?")
