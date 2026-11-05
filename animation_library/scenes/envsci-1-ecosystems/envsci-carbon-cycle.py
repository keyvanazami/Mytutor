import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403
from style import _edge_point  # noqa: E402

META = {
    "id": "envsci-carbon-cycle",
    "title": "The carbon cycle: fast exchanges and slow reservoirs",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 1: The Living World: Ecosystems",
    "ced_topics": ["1.4"],
    "concept": "Carbon moves quickly between the atmosphere, organisms and the ocean by photosynthesis, respiration, decomposition and diffusion, but sits for millions of years in sediments and fossil fuels; burning fossil fuels moves that slow reservoir into the air faster than sinks can take it back",
    "description": "Reservoir boxes for the atmosphere, plants, animals, soil, ocean and fossil fuels are linked by arrows: photosynthesis pulls CO₂ down, respiration and decomposition push it back, the ocean exchanges CO₂ with the air, and burial makes fossil fuels slowly; then a thick combustion arrow fires from fossil fuels to the air and a CO₂ meter in the corner rises.",
    "tags": ["carbon cycle", "photosynthesis", "cellular respiration", "decomposition", "combustion of fossil fuels", "carbon sink", "carbon reservoir", "ocean absorbs CO2", "sedimentation and burial", "atmospheric carbon dioxide"],
    "aliases": ["what are the steps of the carbon cycle", "what is a carbon sink", "why does burning fossil fuels raise CO2"],
    "example": "reservoirs: atmosphere, plants, animals, soil, ocean, fossil fuels",
}


class EnvsciCarbonCycle(BoardScene):
    def construct(self):
        self.title("The carbon cycle")
        atm = box("Atmosphere CO₂", C1).move_to([0, 2.2, 0])
        plants = box("Plants", C2).move_to([-4.8, 0.3, 0])
        animals = box("Animals", C3).move_to([-2.2, 0.3, 0])
        soil = box("Soil, dead matter", GREY_B).move_to([-3.6, -1.8, 0])
        ocean = box("Ocean", BLUE_D).move_to([4.6, 0.3, 0])
        fossil = box("Fossil fuels,\nsediments", GREY_D, fill=0.5).move_to([2.2, -1.9, 0])
        self.play(LaggedStart(*[FadeIn(b) for b in (atm, plants, animals, soil, ocean, fossil)], lag_ratio=0.15),
                  run_time=1.4)
        self.caption("Carbon is stored in reservoirs and moves between them.", wait=0.6)

        def ar(a, b, color, label, side=LEFT, shift=ORIGIN):
            s, e = _edge_point(a, b.get_center()) + shift, _edge_point(b, a.get_center()) + shift
            g = Arrow(s, e, buff=0.08, color=color, stroke_width=4, max_tip_length_to_length_ratio=0.15)
            return g, T(label, 22, color).next_to(g, side, buff=0.08)

        ph, ph_l = ar(atm, plants, C2, "photosynthesis", LEFT, LEFT * 0.25)
        rs, rs_l = ar(animals, atm, C3, "respiration", RIGHT, ORIGIN)
        rs_l.shift(DOWN * 0.15 + LEFT * 0.1)
        eat = Arrow(plants.get_right(), animals.get_left(), buff=0.08, color=GREY_A, stroke_width=4)
        dec, dec_l = ar(soil, atm, GREY_A, "decomposition", RIGHT, RIGHT * 0.1)
        dec_l.shift(DOWN * 0.45 + LEFT * 0.45)
        die = Arrow(plants.get_bottom(), soil.get_top() + LEFT * 0.6, buff=0.08, color=GREY_A, stroke_width=4)
        self.play(GrowArrow(ph), FadeIn(ph_l), run_time=0.8)
        self.play(GrowArrow(eat), GrowArrow(rs), FadeIn(rs_l), run_time=0.8)
        self.play(GrowArrow(die), GrowArrow(dec), FadeIn(dec_l), run_time=0.8)
        self.caption("Fast: photosynthesis in, respiration out.", color=C2, wait=0.6)

        oc_in = Arrow(atm.get_right() + DOWN * 0.1, ocean.get_top() + LEFT * 0.3, buff=0.08, color=BLUE_B, stroke_width=4)
        oc_out = Arrow(ocean.get_top() + RIGHT * 0.3, atm.get_right() + UP * 0.15 + RIGHT * 0.6, buff=0.08,
                       color=BLUE_B, stroke_width=4)
        oc_l = T("exchange", 22, BLUE_B).next_to(oc_out, RIGHT, buff=0.08)
        bur = Arrow(ocean.get_bottom(), fossil.get_top() + RIGHT * 0.4, buff=0.08, color=GREY_B, stroke_width=4)
        bur_l = T("burial (very slow)", 22, GREY_B).next_to(bur, RIGHT, buff=0.1)
        self.play(GrowArrow(oc_in), GrowArrow(oc_out), FadeIn(oc_l), run_time=0.8)
        self.play(GrowArrow(bur), FadeIn(bur_l), run_time=0.8)
        self.caption("Slow: carbon buried for millions of years.", color=GREY_A, wait=0.6)

        meter_bg = Rectangle(width=0.45, height=1.4, stroke_color=CHALK, stroke_width=2).move_to([-6.3, 2.0, 0])
        lvl = ValueTracker(0.5)
        fill = always_redraw(lambda: Rectangle(width=0.45, height=1.4 * lvl.get_value(), stroke_width=0,
                                               fill_color=RED_C, fill_opacity=0.8).align_to(meter_bg, DOWN)
                             .set_x(meter_bg.get_x()))
        m_l = T("CO₂", 24, RED_C).next_to(meter_bg, RIGHT, buff=0.12).align_to(meter_bg, UP)
        self.play(FadeIn(meter_bg), FadeIn(fill), FadeIn(m_l), run_time=0.6)
        comb = CurvedArrow(fossil.get_top() + LEFT * 0.4, atm.get_bottom() + RIGHT * 0.5, angle=0.25,
                           color=RED_C, stroke_width=9, tip_length=0.3)
        comb_l = T("combustion", 26, RED_C).move_to([2.6, 0.2, 0])
        self.play(Create(comb), FadeIn(comb_l), lvl.animate.set_value(0.92), run_time=2)
        self.caption("Burning fossil fuels releases that carbon fast.", color=RED_C, wait=0.6)
        self.caption("Sinks can't keep up, so atmospheric CO₂ rises.", wait=1.4)
        self.ending("Is your process a carbon source or a sink?")
