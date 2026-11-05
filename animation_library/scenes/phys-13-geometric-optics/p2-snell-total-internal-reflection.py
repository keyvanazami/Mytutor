import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-snell-total-internal-reflection",
    "title": "Snell's law, critical angle and total internal reflection",
    "courses": ["AP Physics 2"],
    "unit": "Phys 13: Geometric Optics",
    "ced_topics": ["13.3"],
    "concept": "Light crossing a boundary obeys n₁ sin θ₁ = n₂ sin θ₂, bending away from the normal when it enters a medium with smaller n; past the critical angle, sin θc = n₂/n₁, no light is transmitted and all of it reflects (total internal reflection)",
    "description": "A ray in water (n = 1.33) hits the surface with air (n = 1.00). At 30° it refracts to 41.7°, bending away from the normal, with a faint reflected ray. As the angle of incidence grows the refracted ray tilts toward the surface; at the critical angle 48.8° it skims along the surface, and beyond that (65°) the refracted ray disappears and the reflected ray turns bright: total internal reflection. Live readouts show θ₁, θ₂ and n₁ sin θ₁ = n₂ sin θ₂.",
    "tags": ["Snell's law", "refraction", "index of refraction", "critical angle", "total internal reflection", "bending toward or away from the normal", "angle of incidence", "angle of refraction", "fiber optics", "light from water to air"],
    "aliases": ["when does total internal reflection happen", "how do I find the critical angle", "which way does light bend going into air"],
    "example": "water n = 1.33 to air: 30° → 41.7°, critical angle 48.8°",
}

N1, N2 = 1.33, 1.00


class P2SnellTotalInternalReflection(BoardScene):
    def construct(self):
        self.title("Snell's law and total internal reflection")
        O = np.array([-2.4, 0.1, 0])
        water = Rectangle(width=8.2, height=2.7, stroke_width=0).set_fill(C1, 0.25).move_to([-2.4, 0.1 - 1.35, 0])
        surf = Line([-6.5, 0.1, 0], [1.7, 0.1, 0], color=C1, stroke_width=3)
        normal = DashedLine(O + DOWN * 2.6, O + UP * 2.6, color=GREY_A, stroke_width=2)
        labs = VGroup(T("air  n = 1.00", SMALL, GREY_A).move_to([-5.0, 2.4, 0]), T("water  n = 1.33", SMALL, C1).move_to([-4.8, -2.3, 0]))
        self.play(FadeIn(water), Create(surf), Create(normal), FadeIn(labs), run_time=0.9)
        th = ValueTracker(30.0)
        L = 2.5

        def rays():
            a = np.radians(th.get_value())
            g = VGroup()
            inc = O + L * np.array([-np.sin(a), -np.cos(a), 0])
            g.add(Arrow(inc, O, buff=0, color=HI, stroke_width=5, max_tip_length_to_length_ratio=0.12))
            sn = N1 * np.sin(a) / N2
            tir = sn >= 0.9999
            refl = O + L * np.array([np.sin(a), -np.cos(a), 0])
            g.add(Arrow(O, refl, buff=0, color=HI, stroke_width=5 if tir else 2, max_tip_length_to_length_ratio=0.12)
                  .set_opacity(1 if tir else 0.35))
            if not tir:
                b = np.arcsin(sn)
                g.add(Arrow(O, O + L * np.array([np.sin(b), np.cos(b), 0]), buff=0, color=C3, stroke_width=5,
                            max_tip_length_to_length_ratio=0.12))
            return g
        rr = always_redraw(rays)

        def readout():
            a = th.get_value()
            sn = N1 * np.sin(np.radians(a))
            t2 = f"θ₂ = {np.degrees(np.arcsin(min(sn, 1))):.1f}°" if sn < 0.9999 else "no refracted ray"
            return side_panel(T("n₁ sin θ₁ = n₂ sin θ₂", SMALL, HI), T(f"θ₁ = {a:.1f}°", SMALL, HI), T(t2, SMALL, C3),
                              T("sin θc = 1.00/1.33", SMALL, GREY_A), T("θc = 48.8°", SMALL, GREY_A),
                              center_x=4.6, width=3.8, top=2.4, buff=0.3)
        ro = always_redraw(readout)
        self.play(FadeIn(rr), FadeIn(ro))
        self.caption("Light goes from water (1.33) into air (1.00).", wait=1.0)
        self.caption("It bends away from the normal: 30° → 41.7°.", color=C3, wait=1.0)
        self.play(th.animate.set_value(45), run_time=2)
        self.caption("Bigger angle: the refracted ray nears the surface.", wait=0.4)
        self.play(th.animate.set_value(48.7), run_time=1.5)
        self.caption("Critical angle 48.8°: it skims the surface.", color=HI, wait=1.0)
        self.play(th.animate.set_value(65), run_time=2)
        self.caption("Beyond it: total internal reflection.", color=HI, wait=1.4)
        self.caption("Only from higher n to lower n.", wait=1.2)
        self.ending("Is your light entering a higher or a lower n?")
