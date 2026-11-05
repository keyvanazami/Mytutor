import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-ksp-common-ion",
    "title": "Solubility equilibrium (Ksp) and the common-ion effect",
    "courses": ["AP Chemistry"],
    "unit": "Chem 7: Equilibrium",
    "ced_topics": ["7.11", "7.12"],
    "concept": "A slightly soluble salt reaches a dynamic equilibrium with its ions described by Ksp; the molar solubility s comes from Ksp, and adding a common ion shifts the equilibrium left so less of the salt dissolves",
    "description": "A beaker with solid AgCl on the bottom releases a few Ag⁺ and Cl⁻ ions; the panel writes AgCl(s) ⇌ Ag⁺ + Cl⁻, Ksp = [Ag⁺][Cl⁻] = 1.8×10⁻¹⁰ and s² = Ksp so s = 1.3×10⁻⁵ M; then extra Cl⁻ from NaCl pours in, two Ag⁺ ions with Cl⁻ return to the solid, and s × 0.10 = 1.8×10⁻¹⁰ gives s = 1.8×10⁻⁹ M.",
    "tags": ["Ksp", "solubility product", "molar solubility", "common-ion effect", "slightly soluble salt", "AgCl solubility", "dissolution equilibrium", "le chatelier solubility", "precipitate", "s squared"],
    "aliases": ["how do I find molar solubility from Ksp", "why does adding NaCl lower the solubility of AgCl", "what is the common ion effect"],
    "example": "AgCl, Ksp = 1.8×10⁻¹⁰: s = 1.3×10⁻⁵ M in water, 1.8×10⁻⁹ M in 0.10 M NaCl",
}


def ion(label, color, r=0.36):
    c = Circle(radius=r, color=color, stroke_width=3).set_fill(color, 0.4)
    return VGroup(c, T(label, 22, CHALK).move_to(c))


class ChemKspCommonIon(BoardScene):
    def construct(self):
        self.title("Ksp and the common-ion effect")
        bk = VGroup(Line([-6.4, 1.8, 0], [-6.4, -2.5, 0]), Line([-6.4, -2.5, 0], [-2.4, -2.5, 0]),
                    Line([-2.4, -2.5, 0], [-2.4, 1.8, 0])).set_color(GREY_A).set_stroke(width=4)
        water = Rectangle(width=4.0, height=3.9, stroke_width=0, fill_color=BLUE_E, fill_opacity=0.35).move_to([-4.4, -0.55, 0])
        solid = Rectangle(width=3.0, height=0.5, stroke_width=0, fill_color=GREY_B, fill_opacity=0.7).move_to([-4.4, -2.2, 0])
        sl = T("AgCl(s)", 26, BOARD).move_to(solid)
        self.play(Create(bk), FadeIn(water), FadeIn(solid), FadeIn(sl), run_time=0.9)
        ag = [ion("Ag⁺", GREY_B).move_to([-4.4 + d, -2.2, 0]) for d in (-1.0, 0.0, 1.0)]
        cl = [ion("Cl⁻", GREEN_C).move_to([-4.4 + d, -2.2, 0]) for d in (-0.5, 0.5, 1.2)]
        targets = [[-5.6, 0.9], [-4.0, 0.2], [-3.0, 1.1], [-5.0, -0.4], [-3.4, -0.9], [-5.6, -1.2]]
        self.play(*[m.animate.move_to([*p, 0]) for m, p in zip(ag + cl, targets)], run_time=1.6)
        self.caption("A little AgCl dissolves into Ag⁺ and Cl⁻.", wait=0.5)
        p = side_panel(T("AgCl(s) ⇌ Ag⁺ + Cl⁻", MID, CHALK),
                       T("Ksp = [Ag⁺][Cl⁻] = 1.8×10⁻¹⁰", MID, HI),
                       T("s · s = 1.8×10⁻¹⁰", MID, CHALK),
                       T("s = 1.3×10⁻⁵ M", MID, C2),
                       center_x=2.6, width=6.4, top=2.6, buff=0.25)
        self.play(Write(p[0]), Write(p[1]), run_time=1.3)
        self.caption("At equilibrium: Ksp = [Ag⁺][Cl⁻].", wait=0.4)
        self.play(Write(p[2]), Write(p[3]), run_time=1.2)
        self.caption("Each AgCl gives one of each ion: s² = Ksp.", wait=0.8)
        extra = [ion("Cl⁻", GREEN_C).move_to([-4.4 + dx, 2.6, 0]) for dx in (-1.2, -0.3, 0.6, 1.4)]
        nacl = T("+ NaCl", 28, GREEN_B).move_to([-4.4, 2.3, 0])
        drops = [[-5.5, 0.0], [-4.6, 1.2], [-3.3, 0.1], [-4.2, -1.1]]
        self.play(FadeIn(nacl), *[FadeIn(e) for e in extra], run_time=0.5)
        self.play(*[e.animate.move_to([*d, 0]) for e, d in zip(extra, drops)], FadeOut(nacl), run_time=1.0)
        self.caption("Add Cl⁻ (a common ion): the equilibrium shifts left.", wait=0.2)
        self.play(ag[0].animate.move_to([-5.3, -2.2, 0]), cl[0].animate.move_to([-4.85, -2.2, 0]),
                  ag[1].animate.move_to([-3.95, -2.2, 0]), cl[1].animate.move_to([-3.5, -2.2, 0]), run_time=1.3)
        self.play(FadeOut(VGroup(ag[0], cl[0], ag[1], cl[1])), solid.animate.stretch_to_fit_height(0.6).align_to(solid, DOWN),
                  run_time=0.5)
        q = VGroup(T("in 0.10 M NaCl:", MID, GREEN_B), T("s × 0.10 = 1.8×10⁻¹⁰", MID, CHALK),
                   T("s = 1.8×10⁻⁹ M  (much less)", MID, C3)).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        q.next_to(p, DOWN, buff=0.4, aligned_edge=LEFT)
        self.play(Write(q), run_time=1.6)
        self.caption("Less AgCl can dissolve with Cl⁻ already there.", wait=1.4)
        self.ending("What ions does your salt give, and is one already present?")
