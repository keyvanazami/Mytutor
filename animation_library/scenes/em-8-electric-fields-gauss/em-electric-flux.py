import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-electric-flux",
    "title": "Electric flux through a tilted surface",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 8: Electric Charges, Fields, and Gauss's Law",
    "ced_topics": ["8.5"],
    "concept": "Electric flux Φ = ∫E·dA measures how much field passes through a surface; for a flat area in a uniform field it is E A cos θ, with θ between E and the area vector",
    "description": "Uniform horizontal field lines cross a flat 0.5 m² surface seen edge-on; the lines that pass through it light up. As the surface tilts from face-on (θ = 0) to 60° to edge-on (90°), fewer lines get through and the readout drops from 100 to 50 to 0 N·m²/C, matching Φ = E A cos θ with E = 200 N/C.",
    "tags": ["electric flux", "flux through a surface", "E A cos theta", "area vector", "angle between field and area", "uniform electric field", "field lines through area", "phi = integral E dot dA", "Gauss's law flux"],
    "aliases": ["what is electric flux", "which angle do I use in E A cos theta", "why is flux zero when the surface is parallel to the field"],
    "example": "E = 200 N/C, A = 0.5 m², θ = 0°, 60°, 90° → Φ = 100, 50, 0 N·m²/C",
}


class EmElectricFlux(BoardScene):
    def construct(self):
        self.title("Electric flux")
        C = np.array([-2.4, 0.1, 0])
        half = 1.5
        ys = np.arange(-2.3, 2.5, 0.4)
        field = VGroup(*[Arrow([-6.5, y, 0], [1.4, y, 0], buff=0, color=GREY_B, stroke_width=2,
                               max_tip_length_to_length_ratio=0.02, tip_length=0.15) for y in ys])
        elab = T("E", MID, GREY_A).next_to(field, RIGHT, buff=0.15).shift(UP * 1.5)
        self.play(LaggedStart(*[GrowArrow(a) for a in field], lag_ratio=0.05), Write(elab), run_time=1.2)
        th = ValueTracker(0.0)

        def surf():
            t = th.get_value()
            d = np.array([-np.sin(t), np.cos(t), 0])
            n = np.array([np.cos(t), np.sin(t), 0])
            s = Line(C - d * half, C + d * half, color=C3, stroke_width=10)
            nv = Arrow(C, C + n * 1.3, buff=0, color=C2, stroke_width=6, max_tip_length_to_length_ratio=0.25)
            na = T("A", SMALL, C2).next_to(nv.get_end(), UR, buff=0.05)
            return VGroup(s, nv, na)

        def lit():
            hh = half * np.cos(th.get_value())
            return VGroup(*[Line([-6.5, y, 0], [1.3, y, 0], color=HI, stroke_width=4)
                            for y in ys if abs(y - C[1]) < hh - 1e-6])

        def readout():
            t = th.get_value()
            return VGroup(T(f"θ = {np.degrees(t):.0f}°", MID, C2),
                          T(f"Φ = {200 * 0.5 * np.cos(t):.0f} N·m²/C", MID, HI)).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to([4.6, 0.2, 0])

        L, S, R = always_redraw(lit), always_redraw(surf), always_redraw(readout)
        self.play(FadeIn(S))
        given = VGroup(T("E = 200 N/C", SMALL), T("A = 0.5 m²", SMALL)).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([4.6, 2.2, 0])
        self.play(Write(given))
        self.caption("Flux counts field lines through a surface.", wait=0.8)
        self.play(FadeIn(L), FadeIn(R))
        formula = T("Φ = E A cos θ", MID, HI).move_to([4.6, -1.8, 0])
        self.caption("Face-on (θ = 0): the most lines get through.", wait=1.0)
        self.play(th.animate.set_value(PI / 3), run_time=2.0)
        self.caption("Tilt it 60°: only half the lines cross.", wait=1.2)
        self.play(th.animate.set_value(PI / 2), run_time=1.6)
        self.caption("Edge-on (θ = 90°): no lines cross, Φ = 0.", wait=1.0)
        self.play(Write(formula), th.animate.set_value(0.0), run_time=1.6)
        self.caption("θ is measured from E to the area vector A.", color=C2, wait=1.6)
        self.ending("What is the angle between E and A in your problem?")
