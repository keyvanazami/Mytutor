import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-greenhouse-effect",
    "title": "The greenhouse effect",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 9: Global Change",
    "ced_topics": ["9.3", "9.4"],
    "concept": "Sunlight (mostly visible, short-wave) passes through the atmosphere and warms the surface; the surface gives off infrared (long-wave) radiation, which greenhouse gases such as CO₂, CH₄, H₂O and N₂O absorb and re-emit in all directions, some back down, so more greenhouse gas means a warmer surface",
    "description": "Yellow sunlight arrows pass through the atmosphere band and hit the ground, which glows; red wavy infrared arrows rise from the ground, and some hit greenhouse gas molecules in the atmosphere and are sent back down while others escape to space. More CO₂ molecules are then added, more red arrows bounce back down and a thermometer beside the ground rises.",
    "tags": ["greenhouse effect", "greenhouse gases", "infrared radiation", "carbon dioxide", "methane", "global warming", "visible light", "heat trapping", "enhanced greenhouse effect", "global warming potential"],
    "aliases": ["how does the greenhouse effect work", "why do greenhouse gases trap heat", "what is the difference between visible and infrared radiation in the greenhouse effect"],
    "example": "greenhouse gases: CO₂, CH₄, H₂O, N₂O",
}


def wavy(start, end, color, amp=0.08, waves=5):
    start, end = np.array(start, dtype=float), np.array(end, dtype=float)
    d = end - start
    n = np.array([-d[1], d[0], 0]) / np.linalg.norm(d)
    pts = [start + d * t + n * amp * np.sin(2 * np.pi * waves * t) for t in np.linspace(0, 0.85, 60)]
    curve = VMobject(color=color, stroke_width=4).set_points_smoothly(pts)
    tip = Arrow(pts[-1], end, buff=0, color=color, stroke_width=4, max_tip_length_to_length_ratio=0.9)
    return VGroup(curve, tip)


class EnvsciGreenhouseEffect(BoardScene):
    def construct(self):
        self.title("The greenhouse effect")
        ground = Rectangle(width=13.2, height=0.6, stroke_width=0, fill_color="#5a4a35", fill_opacity=1).move_to([0, -2.35, 0])
        atm = Rectangle(width=13.2, height=1.2, stroke_width=0, fill_color=BLUE_E, fill_opacity=0.45).move_to([0, 0.75, 0])
        al = T("atmosphere", 22, C1).move_to([-5.6, 1.15, 0])
        space = T("space", 22, GREY_A).move_to([-5.9, 2.5, 0])
        self.play(FadeIn(ground), FadeIn(atm), FadeIn(al), FadeIn(space), run_time=0.8)
        rng = np.random.default_rng(4)
        mols = VGroup(*[atom("CO₂", GREY_B, radius=0.26, size=16).move_to([x, 0.75 + rng.uniform(-0.3, 0.3), 0])
                        for x in (-3.2, -0.6, 2.2, 4.8)])
        self.play(FadeIn(mols), run_time=0.5)

        sun = [Arrow([x - 0.8, 3.0, 0], [x, -2.05, 0], buff=0, color=HI, stroke_width=5) for x in (-3.0, -0.6, 1.8)]
        self.play(LaggedStart(*[GrowArrow(a) for a in sun], lag_ratio=0.2), run_time=1.2)
        self.play(ground.animate.set_fill("#8a5a35"), run_time=0.5)
        self.caption("Visible sunlight passes through and warms the ground.", color=HI, wait=0.3)
        self.play(*[FadeOut(a) for a in sun], run_time=0.4)

        esc = wavy([-1.8, -2.0, 0], [-1.2, 2.8, 0], RED_C)
        hit = []
        for m in (mols[1], mols[2]):
            hit.append(wavy([m.get_x() - 0.4, -2.0, 0], m.get_center() + DOWN * 0.3, RED_C))
        self.play(*[Create(w) for w in (esc, *hit)], run_time=1.2)
        self.caption("The warm ground gives off infrared (heat).", color=RED_C, wait=0.2)
        back = [wavy(m.get_center() + DOWN * 0.3, [m.get_x() + 0.6, -2.0, 0], RED_C) for m in (mols[1], mols[2])]
        self.play(*[Indicate(m, color=RED_C) for m in (mols[1], mols[2])], run_time=0.5)
        self.play(*[Create(w) for w in back], run_time=1)
        self.caption("Greenhouse gases absorb it and send some back down.", color=C1, wait=0.3)

        th_x = 5.9
        tube = RoundedRectangle(width=0.3, height=2.2, corner_radius=0.15, stroke_color=CHALK, stroke_width=2).move_to([th_x, -0.9, 0])
        lvl = ValueTracker(0.4)
        merc = always_redraw(lambda: Rectangle(width=0.18, height=2.0 * lvl.get_value(), stroke_width=0, fill_color=RED_C, fill_opacity=1)
                             .align_to(tube, DOWN).shift(UP * 0.1).set_x(th_x))
        self.play(FadeIn(tube), FadeIn(merc), run_time=0.4)
        extra = VGroup(*[atom("CO₂", GREY_B, radius=0.26, size=16).move_to([x, 0.75 + rng.uniform(-0.3, 0.3), 0])
                         for x in (-4.4, -1.9, 0.8, 3.5)])
        self.play(FadeIn(extra, scale=0.5), run_time=0.7)
        self.caption("Burning fossil fuels adds more CO₂...", wait=0.2)
        more = [wavy(m.get_center() + DOWN * 0.3, [m.get_x() + 0.5, -2.0, 0], RED_C) for m in extra]
        self.play(*[Create(w) for w in more], lvl.animate.set_value(0.85), run_time=1.6)
        self.caption("...more heat returns, so the surface warms.", color=RED_C, wait=1.4)
        self.ending("Which gas or step is your question about?")
