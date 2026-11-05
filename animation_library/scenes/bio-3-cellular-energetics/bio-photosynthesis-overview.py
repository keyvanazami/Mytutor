import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-photosynthesis-overview",
    "title": "Photosynthesis: light reactions feed the Calvin cycle",
    "courses": ["AP Biology"],
    "unit": "Bio 3: Cellular Energetics",
    "ced_topics": ["3.4"],
    "concept": "In the thylakoid membranes the light-dependent reactions use light energy to split water (releasing O₂) and make ATP and NADPH; in the stroma the Calvin cycle spends that ATP and NADPH to fix CO₂ into sugar (G3P), returning ADP and NADP⁺ to be recharged",
    "description": "Light waves hit a 'light reactions (thylakoid)' box; H₂O flows in and O₂ flows out. Dots labelled ATP and NADPH travel along an arrow to a spinning Calvin cycle in the stroma, CO₂ enters the cycle and G3P/sugar leaves it, and dots labelled ADP and NADP⁺ travel back to be recharged. The overall equation 6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂ ends it.",
    "tags": ["photosynthesis", "light-dependent reactions", "Calvin cycle", "thylakoid", "stroma", "ATP and NADPH", "carbon fixation", "water splitting releases oxygen", "G3P sugar", "chloroplast"],
    "aliases": ["how are the light reactions and Calvin cycle connected", "where does the oxygen in photosynthesis come from", "what does the Calvin cycle need"],
    "example": "6CO₂ + 6H₂O + light → C₆H₁₂O₆ + 6O₂",
}


class BioPhotosynthesisOverview(BoardScene):
    def construct(self):
        self.title("Photosynthesis: two linked stages")
        lr = box("light reactions\n(thylakoid)", C2, MID, width=3.6, height=1.9).move_to([-3.4, 0, 0])
        cc = Arc(radius=1.15, start_angle=PI / 2 + 0.3, angle=TAU - 0.6, color=C1, stroke_width=6).move_to([3.4, 0, 0])
        cc.add_tip(tip_length=0.3)
        cl = VGroup(T("Calvin", MID, C1), T("cycle", MID, C1)).arrange(DOWN, buff=0.08).move_to([3.4, 0, 0])
        sl = T("(stroma)", 24, C1).move_to([5.2, -1.45, 0])
        self.play(FadeIn(lr), Create(cc), Write(cl), Write(sl), run_time=1.2)

        waves = VGroup(*[FunctionGraph(lambda x, k=k: 0.12 * np.sin(9 * x), x_range=[0, 1.6], color=HI, stroke_width=4)
                         .rotate(-0.6).move_to([-5.5 + 0.55 * k, 1.95 + 0.25 * k, 0]) for k in range(3)])
        ll = T("light", SMALL, HI).move_to([-6.0, 2.75, 0])
        self.play(LaggedStart(*[Create(w) for w in waves], lag_ratio=0.2), Write(ll), run_time=1.0)
        self.caption("Light reactions capture light energy.", wait=0.8)

        h2o = T("H₂O", MID, C1).move_to([-4.6, -2.35, 0])
        o2 = T("O₂", MID, CHALK).move_to([-2.2, -2.35, 0])
        a_h2o = Arrow(h2o.get_top(), [-4.6, -0.95, 0], buff=0.08, color=C1, stroke_width=5)
        a_o2 = Arrow([-2.2, -0.95, 0], o2.get_top(), buff=0.08, color=CHALK, stroke_width=5)
        self.play(Write(h2o), GrowArrow(a_h2o))
        self.play(GrowArrow(a_o2), Write(o2))
        self.caption("Water is split; O₂ is released.", wait=0.8)

        top = Arrow([-1.5, 0.45, 0], [2.15, 0.45, 0], buff=0, color=HI, stroke_width=5)
        bot = Arrow([2.15, -0.45, 0], [-1.5, -0.45, 0], buff=0, color=GREY_A, stroke_width=5)
        tl = T("ATP, NADPH", SMALL, HI).next_to(top, UP, buff=0.12)
        bl = T("ADP, NADP⁺", SMALL, GREY_A).next_to(bot, DOWN, buff=0.12)
        self.play(GrowArrow(top), Write(tl))
        dots = VGroup(*[Dot([-1.5, 0.45, 0], radius=0.1, color=HI) for _ in range(3)])
        self.play(LaggedStart(*[d.animate.move_to([2.1, 0.45, 0]) for d in dots], lag_ratio=0.3), run_time=1.3)
        self.play(FadeOut(dots, scale=0.5), run_time=0.3)
        self.caption("Their energy is stored in ATP and NADPH.", wait=0.8)

        co2 = T("CO₂", MID, CHALK).move_to([3.4, 2.5, 0])
        sugar = T("G3P → sugar", MID, C2).move_to([3.4, -2.35, 0])
        a_co2 = Arrow(co2.get_bottom(), [3.4, 1.2, 0], buff=0.08, color=CHALK, stroke_width=5)
        a_sug = Arrow([3.4, -1.2, 0], sugar.get_top(), buff=0.08, color=C2, stroke_width=5)
        self.play(Write(co2), GrowArrow(a_co2))
        self.play(Rotate(cc, -TAU, about_point=[3.4, 0, 0]), GrowArrow(a_sug), Write(sugar), run_time=1.6)
        self.caption("The Calvin cycle uses them to fix CO₂ into sugar.", wait=1.0)
        self.play(GrowArrow(bot), Write(bl))
        back = VGroup(*[Dot([2.15, -0.45, 0], radius=0.1, color=GREY_A) for _ in range(3)])
        self.play(LaggedStart(*[d.animate.move_to([-1.45, -0.45, 0]) for d in back], lag_ratio=0.3), run_time=1.3)
        self.play(FadeOut(back, scale=0.5), Indicate(lr, color=C2), run_time=0.6)
        self.caption("ADP and NADP⁺ go back to be recharged.", wait=1.0)
        self.caption("6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂ (light energy)", color=C2, wait=1.4)
        self.ending("Which stage makes or uses your molecule?")
