import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403
from style import _edge_point  # noqa: E402

META = {
    "id": "envsci-nitrogen-cycle",
    "title": "The nitrogen cycle",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 1: The Living World: Ecosystems",
    "ced_topics": ["1.5"],
    "concept": "Most organisms cannot use N₂ gas; bacteria fix it into ammonium, nitrify it to nitrate that plants assimilate, decomposers return it as ammonium (ammonification) and denitrifying bacteria send it back to the air as N₂",
    "description": "One nitrogen atom (a yellow dot) travels the cycle: N₂ in the air is fixed by bacteria into NH₄⁺ in the soil, nitrified to NO₂⁻ then NO₃⁻, taken up by a plant (assimilation), returned to the soil as NH₄⁺ when the plant dies (ammonification), and finally denitrified from NO₃⁻ back to N₂ gas.",
    "tags": ["nitrogen cycle", "nitrogen fixation", "nitrification", "assimilation", "ammonification", "denitrification", "ammonium and nitrate", "nitrogen-fixing bacteria", "limiting nutrient", "biogeochemical cycle"],
    "aliases": ["what are the steps of the nitrogen cycle", "what is the difference between nitrification and denitrification", "how do plants get nitrogen"],
    "example": "N₂ → NH₄⁺ → NO₂⁻ → NO₃⁻ → plant → NH₄⁺ ; NO₃⁻ → N₂",
}


class EnvsciNitrogenCycle(BoardScene):
    def construct(self):
        self.title("The nitrogen cycle")
        air = box("N₂ gas in the air", C1, SMALL).move_to([0, 2.15, 0])
        nh4 = box("NH₄⁺\nammonium", C2, SMALL).move_to([-2.1, -1.7, 0])
        no2 = box("NO₂⁻", C2, SMALL).move_to([0.6, -1.7, 0])
        no3 = box("NO₃⁻\nnitrate", C2, SMALL).move_to([3.3, -1.7, 0])
        plant = box("Plants,\nanimals", C3, SMALL).move_to([5.4, 0.7, 0])
        dead = box("Dead matter,\nwaste", GREY_B, SMALL).move_to([-5.4, -1.7, 0])
        soil = Line([-6.8, -0.75, 0], [6.8, -0.75, 0], color=GREY_B, stroke_width=2)
        soil_l = T("soil", 20, GREY_B).move_to([6.3, -1.0, 0])
        self.play(FadeIn(air), Create(soil), FadeIn(soil_l), run_time=0.8)
        self.caption("Air is 78% N₂, but most life can't use it.", wait=0.8)

        def arc(a, b, label, color, angle=0.0, where=UP):
            ar = CurvedArrow(_edge_point(a, b.get_center()), _edge_point(b, a.get_center()), angle=angle,
                             color=color, stroke_width=4, tip_length=0.22)
            lab = T(label, 22, color).next_to(ar, where, buff=0.08)
            return ar, lab

        dot = Dot(air.get_center(), radius=0.13, color=HI)
        self.add(dot)
        f_ar, f_lab = arc(air, nh4, "fixation (bacteria)", HI, angle=0.35, where=LEFT * 0.3 + UP * 0.1)
        f_lab.move_to([-3.2, 1.0, 0])
        self.play(FadeIn(nh4), Create(f_ar), FadeIn(f_lab), MoveAlongPath(dot, f_ar), run_time=1.6)
        self.caption("Fixation: bacteria turn N₂ into ammonium.", color=HI, wait=0.6)

        n1 = Arrow(nh4.get_right(), no2.get_left(), buff=0.1, color=C2, stroke_width=4)
        n2 = Arrow(no2.get_right(), no3.get_left(), buff=0.1, color=C2, stroke_width=4)
        n_lab = T("nitrification", 22, C2).next_to(VGroup(no2), DOWN, buff=0.15)
        self.play(FadeIn(no2), GrowArrow(n1), dot.animate.move_to(no2), run_time=0.9)
        self.play(FadeIn(no3), GrowArrow(n2), FadeIn(n_lab), dot.animate.move_to(no3), run_time=0.9)
        self.caption("Nitrification: ammonium → nitrite → nitrate.", color=C2, wait=0.6)

        a_ar, a_lab = arc(no3, plant, "assimilation", C3, angle=0.5, where=RIGHT)
        a_lab.move_to([5.4, -0.25, 0])
        self.play(FadeIn(plant), Create(a_ar), FadeIn(a_lab), MoveAlongPath(dot, a_ar), run_time=1.3)
        self.caption("Plants take up nitrate to build proteins and DNA.", color=C3, wait=0.6)

        d_ar = Arrow(plant.get_left(), dead.get_top(), buff=0.1, color=GREY_A, stroke_width=4,
                     max_tip_length_to_length_ratio=0.04)
        m_ar = Arrow(dead.get_right(), nh4.get_left(), buff=0.08, color=GREY_A, stroke_width=4)
        m_lab = T("ammonification", 22, GREY_A).move_to([-3.9, -2.5, 0])
        self.play(FadeIn(dead), GrowArrow(d_ar), dot.animate.move_to(dead), run_time=1)
        self.play(GrowArrow(m_ar), FadeIn(m_lab), dot.animate.move_to(nh4), run_time=1)
        self.caption("Decomposers return it to the soil as ammonium.", wait=0.6)

        self.play(dot.animate.move_to(no3), run_time=0.8)
        dn_ar, dn_lab = arc(no3, air, "denitrification", C1, angle=0.4, where=RIGHT)
        dn_lab.move_to([3.0, 1.45, 0])
        self.play(Create(dn_ar), FadeIn(dn_lab), MoveAlongPath(dot, dn_ar), run_time=1.4)
        self.caption("Denitrifying bacteria send nitrate back to N₂.", color=C1, wait=1.4)
        self.ending("Which step and which form of N is your question about?")
