import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-amperes-law-wire",
    "title": "Ampère's law: the magnetic field around a long straight wire",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 12: Magnetic Fields and Electromagnetism",
    "ced_topics": ["12.3", "12.4"],
    "concept": "Ampère's law, ∮B·dl = μ₀I_enc, applied on a circular loop around a long straight wire (where B is tangent and constant by symmetry) gives B·2πr = μ₀I, so B = μ₀I/(2πr)",
    "description": "A wire carries 10 A out of the page; a circular Amperian loop is drawn around it with B arrows tangent to the loop, counterclockwise by the right-hand rule. The loop grows from 2 cm to 4 cm while the arrows shrink to half, the readout goes from 100 μT to 50 μT, and the steps B(2πr) = μ₀I and B = μ₀I/2πr are written beside it.",
    "tags": ["Ampere's law", "Amperian loop", "magnetic field of a straight wire", "B = mu0 I / 2 pi r", "right-hand rule for wire", "line integral B dot dl", "enclosed current", "field circles a wire", "magnetic field falls as 1/r"],
    "aliases": ["how do I use Ampere's law", "what is the magnetic field around a wire", "which way does B circle a current"],
    "example": "I = 10 A out of the page: B = 100 μT at 2 cm, 50 μT at 4 cm",
}


class EmAmperesLawWire(BoardScene):
    def construct(self):
        self.title("Ampère's law for a wire")
        C = np.array([-3.4, -0.05, 0])
        wire = VGroup(Circle(radius=0.28, color=C3, stroke_width=4).set_fill(C3, 0.3), Dot(radius=0.08, color=C3)).move_to(C)
        wl = T("I = 10 A, out of page", SMALL, C3).move_to([-3.4, 2.6, 0])
        self.play(FadeIn(wire), Write(wl))
        rt = ValueTracker(2.0)
        sc = 0.62

        def loop():
            r = rt.get_value() * sc
            g = VGroup(DashedVMobject(Circle(radius=r, color=C2, stroke_width=3).move_to(C), num_dashes=40))
            L = 2.0 / rt.get_value()
            for a in np.linspace(0, TAU, 8, endpoint=False):
                p = C + r * np.array([np.cos(a), np.sin(a), 0])
                t = np.array([-np.sin(a), np.cos(a), 0])
                g.add(Arrow(p - t * L / 2, p + t * L / 2, buff=0, color=C1, stroke_width=6, max_tip_length_to_length_ratio=0.3))
            return g

        def readout():
            r = rt.get_value()
            return T(f"r = {r:.1f} cm    B = {200 / r:.0f} μT", SMALL, C1).move_to([3.6, -1.9, 0])

        lp = always_redraw(loop)
        self.play(FadeIn(lp))
        self.caption("Right-hand rule: B circles the wire.", color=C1, wait=1.0)
        steps = side_panel(T("∮ B·dl = μ₀ Ienc", SMALL, HI), T("B is tangent, same size on the loop", SMALL),
                           T("B (2πr) = μ₀ I", SMALL, C2), T("B = μ₀ I / (2πr)", MID, HI), center_x=3.6, width=5.6, top=2.6)
        self.play(Write(steps[0]), Write(steps[1]))
        self.caption("Amperian loop: B is tangent and equal all around.", color=C2, wait=1.0)
        self.play(Write(steps[2]), Write(steps[3]))
        self.caption("So ∮B·dl = B(2πr) = μ₀I.", wait=0.8)
        ro = always_redraw(readout)
        self.play(FadeIn(ro))
        self.play(rt.animate.set_value(4.0), run_time=2.5)
        self.caption("Double r: B halves, 100 μT → 50 μT.", color=C1, wait=1.2)
        self.play(rt.animate.set_value(3.0), run_time=1.2)
        self.caption("The loop only 'sees' the current it encloses.", wait=1.4)
        self.ending("What symmetry keeps B constant on your loop?")
