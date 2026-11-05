import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-coal-power-plant",
    "title": "Coal power plant: energy conversions and efficiency",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 6: Energy Resources and Consumption",
    "ced_topics": ["6.5", "6.3"],
    "concept": "A fossil fuel power plant turns chemical energy into thermal energy (steam), then mechanical energy (turbine), then electrical energy (generator); most of the energy is lost as waste heat, so only about a third of the fuel's energy becomes electricity",
    "description": "Boxes for coal, boiler, turbine, generator and grid are joined by arrows, each labelled with its energy form. A yellow energy bar starting at 100 units moves along the chain and red waste-heat arrows peel off at the boiler (stack and cooling water) and turbine, leaving 35 units of electricity at the grid; efficiency = 35 ÷ 100 = 35%.",
    "tags": ["coal power plant", "fossil fuel electricity", "energy conversion", "efficiency", "waste heat", "steam turbine", "generator", "chemical to electrical energy", "thermal pollution", "second law of thermodynamics"],
    "aliases": ["how does a coal power plant make electricity", "why are power plants only about 35% efficient", "what energy conversions happen in a power plant"],
    "example": "100 units of coal energy → 35 units of electricity (35% efficient)",
}


class EnvsciCoalPowerPlant(BoardScene):
    def construct(self):
        self.title("From coal to electricity")
        grp, boxes, arrows = flow("Coal", "Boiler", "Turbine", "Generator", "Grid",
                                  colors=[GREY_B, C3, C1, C2, HI], buff=0.85)
        grp.move_to([0, 1.3, 0])
        forms = ["chemical", "thermal\n(steam)", "mechanical\n(spinning)", "electrical"]
        flabs = VGroup()
        for i, f in enumerate(forms):
            lab = VGroup(*[T(s, 20, GREY_A) for s in f.split("\n")]).arrange(DOWN, buff=0.04)
            lab.next_to(boxes[i], UP, buff=0.15)
            flabs.add(lab)
        self.play(LaggedStart(*[FadeIn(b) for b in boxes], lag_ratio=0.15), run_time=1.2)
        self.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.15), FadeIn(flabs), run_time=1.2)
        self.caption("Burn coal → steam → spin turbine → generator.", wait=0.5)

        val = ValueTracker(100)
        bar_y = -0.6

        def bar():
            w = 3.0 * val.get_value() / 100
            return Rectangle(width=w, height=0.55, stroke_width=0, fill_color=HI, fill_opacity=0.85)

        b = bar().move_to([boxes[0].get_x(), bar_y, 0])
        num = T("100", SMALL, BOARD).move_to(b)
        self.play(GrowFromEdge(b, LEFT), FadeIn(num), run_time=0.6)
        self.caption("Start with 100 units of chemical energy.", color=HI, wait=0.3)
        losses = [(1, 55, "stack + cooling water", 55), (2, 35, "friction, heat", 10)]
        for idx, left, why, lost in losses:
            target_x = boxes[idx].get_x()
            nb = Rectangle(width=3.0 * left / 100, height=0.55, stroke_width=0, fill_color=HI, fill_opacity=0.85).move_to([target_x, bar_y, 0])
            nn = T(str(left), SMALL, BOARD).move_to(nb)
            heat = Arrow([target_x, bar_y - 0.35, 0], [target_x, -2.2, 0], buff=0, color=RED_C, stroke_width=6)
            side = LEFT if idx == 1 else RIGHT
            hl = T(f"−{lost} heat", SMALL, RED_C).next_to(heat, side, buff=0.1).shift(UP * 0.15)
            hw = T(why, 20, RED_C).next_to(hl, DOWN, buff=0.06).align_to(hl, -side)
            self.play(Transform(b, nb), Transform(num, nn), run_time=1)
            self.play(GrowArrow(heat), FadeIn(hl), FadeIn(hw), run_time=0.7)
            if idx == 1:
                self.caption("Most energy leaves as waste heat.", color=RED_C, wait=0.3)
        nb = Rectangle(width=3.0 * 0.35, height=0.55, stroke_width=0, fill_color=HI, fill_opacity=0.85).move_to([boxes[4].get_x(), bar_y, 0])
        nn = T("35", SMALL, BOARD).move_to(nb)
        self.play(Transform(b, nb), Transform(num, nn), run_time=0.8)
        eff = row(T("efficiency =", MID), frac("35", "100", MID, HI), T("= 35%", MID, HI))
        eff.move_to([4.45, -1.75, 0])
        self.play(Write(eff), run_time=1)
        self.caption("Useful output ÷ input: only about a third.", color=HI, wait=1.4)
        self.ending("What is the useful output and the input in your problem?")
