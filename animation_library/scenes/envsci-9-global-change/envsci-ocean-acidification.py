import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-ocean-acidification",
    "title": "Ocean acidification and shell building",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 9: Global Change",
    "ced_topics": ["9.7"],
    "concept": "The ocean absorbs CO₂, which forms carbonic acid and releases H⁺ ions; the extra H⁺ lowers pH and binds carbonate ions (CO₃²⁻), leaving fewer for corals and shellfish to build calcium carbonate shells and skeletons",
    "description": "CO₂ molecules drop from the air into the sea and the reactions appear: CO₂ + H₂O → H₂CO₃ → H⁺ + HCO₃⁻. Red H⁺ dots spread through the water and grab blue carbonate (CO₃²⁻) dots, turning them into bicarbonate, so the carbonate a shell needs disappears and the shell on the sea floor thins. A pH meter moves from 8.2 to 8.1, about 26% more H⁺.",
    "tags": ["ocean acidification", "carbonic acid", "carbonate ions", "calcium carbonate", "coral reefs", "shellfish", "pH drop", "CO2 absorption", "coral bleaching", "ocean as carbon sink"],
    "aliases": ["how does CO2 make the ocean acidic", "why does ocean acidification hurt shells", "how much has ocean pH changed"],
    "example": "ocean pH 8.2 → 8.1 (10^0.1 ≈ 1.26, about 26% more H⁺)",
}


class EnvsciOceanAcidification(BoardScene):
    def construct(self):
        self.title("Ocean acidification")
        sea = Rectangle(width=8.4, height=3.6, stroke_width=0, fill_color=BLUE_E, fill_opacity=0.75).move_to([-2.4, -0.75, 0])
        air = T("air", 22, GREY_A).move_to([-6.1, 1.5, 0])
        self.play(FadeIn(sea), FadeIn(air), run_time=0.6)
        rng = np.random.default_rng(9)
        co3 = VGroup(*[T("CO₃²⁻", 22, C1).move_to([rng.uniform(-6.0, 1.2), rng.uniform(-1.3, 0.6), 0]) for _ in range(7)])
        self.play(FadeIn(co3), run_time=0.5)
        shell = Arc(radius=0.8, start_angle=0, angle=PI, color=CHALK, stroke_width=14).move_to([-2.4, -2.15, 0])
        sl = T("shell (CaCO₃)", 22, CHALK).next_to(shell, RIGHT, buff=0.2)
        self.play(Create(shell), FadeIn(sl), run_time=0.6)
        self.caption("Shells are built from carbonate ions (CO₃²⁻).", color=C1, wait=0.3)

        gas = VGroup(*[T("CO₂", SMALL, GREY_A).move_to([x, 1.8, 0]) for x in (-5.0, -3.0, -1.0, 0.8)])
        self.play(FadeIn(gas), run_time=0.3)
        self.play(*[g.animate.shift(DOWN * 1.0) for g in gas], run_time=1)
        panel = side_panel(T("CO₂ + H₂O → H₂CO₃", SMALL, GREY_A), T("H₂CO₃ → H⁺ + HCO₃⁻", SMALL, RED_C),
                           T("H⁺ + CO₃²⁻ → HCO₃⁻", SMALL, C1), center_x=4.55, width=4.1, top=2.4, buff=0.3)
        self.play(FadeIn(panel[0]), run_time=0.5)
        self.caption("The ocean absorbs CO₂, making carbonic acid.", wait=0.3)
        hs = VGroup(*[T("H⁺", SMALL, RED_C).move_to(g) for g in gas])
        self.play(ReplacementTransform(gas, hs), FadeIn(panel[1]), run_time=0.6)
        self.play(*[h.animate.move_to(co3[i].get_center() + LEFT * 0.45) for i, h in enumerate(hs)], run_time=1.2)
        self.caption("It releases H⁺ ions: the water gets more acidic.", color=RED_C, wait=0.2)
        bic = VGroup(*[T("HCO₃⁻", 22, GREY_A).move_to(co3[i]) for i in range(4)])
        self.play(*[ReplacementTransform(VGroup(hs[i], co3[i]), bic[i]) for i in range(4)], FadeIn(panel[2]), run_time=0.9)
        self.caption("H⁺ grabs carbonate, so less is left for shells.", color=C1, wait=0.2)
        thin = Arc(radius=0.8, start_angle=0, angle=PI, color=CHALK, stroke_width=4).move_to(shell)
        self.play(Transform(shell, thin), run_time=1.2)

        ph = ValueTracker(8.2)
        meter = always_redraw(lambda: T(f"pH {ph.get_value():.2f}", MID, HI).move_to([4.55, -0.6, 0]))
        self.add(meter)
        self.play(ph.animate.set_value(8.1), run_time=1.4)
        note = T("−0.1 pH ≈ 26% more H⁺", SMALL, HI).move_to([4.55, -1.4, 0])
        self.play(FadeIn(note), run_time=0.5)
        self.caption("Shells and corals thin and dissolve.", color=HI, wait=1.4)
        self.ending("What happens to the carbonate in your example?")
