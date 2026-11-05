import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-calorimetry",
    "title": "Calorimetry: heat lost = heat gained (q = mcΔT)",
    "courses": ["AP Chemistry"],
    "unit": "Chem 6: Thermochemistry",
    "ced_topics": ["6.3", "6.4"],
    "concept": "Heat flows from the hotter object to the colder one until they reach the same temperature; in an insulated calorimeter the heat lost by one equals the heat gained by the other, and q = mcΔT for each lets you solve for an unknown",
    "description": "A 50.0 g metal block at 100.0 °C drops into 100.0 g of water at 20.0 °C in a coffee-cup calorimeter; heat arrows flow from the metal into the water while the two thermometer readings move together to 24.0 °C; the panel computes q_water = 100.0 × 4.18 × 4.0 = +1672 J, so q_metal = −1672 J and c_metal = 1672 ÷ (50.0 × 76.0) = 0.440 J/(g·°C).",
    "tags": ["calorimetry", "q = mcΔT", "specific heat capacity", "heat transfer", "thermal equilibrium", "coffee cup calorimeter", "heat lost equals heat gained", "final temperature", "q metal = -q water", "specific heat of a metal"],
    "aliases": ["how do I find the specific heat of a metal", "why is q negative for the metal", "how to solve a calorimetry problem"],
    "example": "50.0 g metal at 100.0 °C into 100.0 g water at 20.0 °C, final 24.0 °C → c = 0.440 J/(g·°C)",
}


class ChemCalorimetry(BoardScene):
    def construct(self):
        self.title("Calorimetry")
        cx = -3.9
        cup = Polygon([cx - 1.6, 0.6, 0], [cx + 1.6, 0.6, 0], [cx + 1.3, -2.4, 0], [cx - 1.3, -2.4, 0],
                      color=GREY_A, stroke_width=4)
        water = Polygon([cx - 1.52, -0.1, 0], [cx + 1.52, -0.1, 0], [cx + 1.29, -2.35, 0], [cx - 1.29, -2.35, 0],
                        stroke_width=0).set_fill(BLUE_D, 0.45)
        cl = T("100.0 g water", 26, BLUE_B).move_to([cx, -1.9, 0])
        metal = Square(side_length=0.9, color=C3, stroke_width=3).set_fill(C3, 0.8).move_to([cx, 2.2, 0])
        ml = T("50.0 g metal", 26, C3).next_to(metal, RIGHT, buff=0.2)
        Tm, Tw = ValueTracker(100.0), ValueTracker(20.0)
        rm = always_redraw(lambda: T(f"metal {Tm.get_value():.1f} °C", MID, C3).move_to([1.3, 2.35, 0]))
        rw = always_redraw(lambda: T(f"water {Tw.get_value():.1f} °C", MID, BLUE_B).move_to([1.3, 1.65, 0]))
        self.play(Create(cup), FadeIn(water), FadeIn(cl), run_time=0.8)
        self.play(FadeIn(metal), FadeIn(ml), FadeIn(rm), FadeIn(rw))
        self.caption("Hot metal (100 °C) into cool water (20 °C).", wait=0.5)
        self.play(metal.animate.move_to([cx, -1.0, 0]), FadeOut(ml), run_time=0.9, rate_func=rate_functions.ease_in_quad)
        arrows = VGroup(*[Arrow(metal.get_center() + d * 0.5, metal.get_center() + d * 1.25, buff=0, color=C3,
                                stroke_width=5, max_tip_length_to_length_ratio=0.35)
                          for d in (LEFT, RIGHT, UP, UL * 0.8, UR * 0.8)])
        self.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.1),
                  Tm.animate.set_value(24.0), Tw.animate.set_value(24.0), water.animate.set_fill(PURPLE_D, 0.5),
                  metal.animate.set_fill(GREY_B, 0.8), run_time=3.0)
        self.caption("Heat flows hot → cold until both reach 24.0 °C.", wait=0.6)
        panel = side_panel(T("q = m c ΔT", MID, HI),
                           T("q_water = 100.0 × 4.18 × 4.0", 28, BLUE_B),
                           T("= +1672 J  (gained)", 28, BLUE_B),
                           T("q_metal = −1672 J  (lost)", 28, C3),
                           T("c = 1672 ÷ (50.0 × 76.0)", 28, CHALK),
                           T("= 0.440 J/(g·°C)", MID, HI), center_x=3.5, width=5.8, top=1.1, buff=0.22)
        self.play(Write(panel[0]), Write(panel[1]), Write(panel[2]), run_time=1.4)
        self.caption("Water's ΔT = 4.0 °C: it gained 1672 J.", wait=0.6)
        self.play(Write(panel[3]), run_time=0.8)
        self.caption("Heat lost by metal = heat gained by water.", wait=0.6)
        self.play(Write(panel[4]), Write(panel[5]), run_time=1.2)
        self.caption("Metal's ΔT = 24.0 − 100.0 = −76.0 °C: solve for c.", wait=1.4)
        self.ending("Which object gains heat and which loses it in your problem?")
