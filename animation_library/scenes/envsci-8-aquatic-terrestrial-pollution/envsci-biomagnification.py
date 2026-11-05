import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-biomagnification",
    "title": "Bioaccumulation and biomagnification of DDT",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 8: Aquatic and Terrestrial Pollution",
    "ced_topics": ["8.8", "8.7"],
    "concept": "Fat-soluble persistent pollutants like DDT and mercury build up in an organism's tissues over its life (bioaccumulation) and become more concentrated at each higher trophic level because each predator eats many contaminated prey (biomagnification)",
    "description": "A food chain climbs from water to zooplankton, small fish, large fish and a fish-eating bird (osprey). Red toxin dots pass up the arrows: many prey with a few dots each feed one predator, which keeps them all. The concentration labels grow from 0.000003 ppm in water to 0.04, 0.5, 2 and 25 ppm, about 10 million times higher at the top, and the bird's eggshells thin.",
    "tags": ["biomagnification", "bioaccumulation", "DDT", "mercury", "persistent organic pollutants", "fat-soluble toxins", "top predators", "trophic levels", "eggshell thinning", "ppm concentration"],
    "aliases": ["what is the difference between bioaccumulation and biomagnification", "why do top predators have the most DDT", "how did DDT hurt bald eagles"],
    "example": "DDT: water 0.000003 ppm → zooplankton 0.04 → small fish 0.5 → large fish 2 → osprey 25 ppm",
}


class EnvsciBiomagnification(BoardScene):
    def construct(self):
        self.title("Biomagnification")
        names = ["water", "zooplankton", "small fish", "large fish", "osprey"]
        ppm = ["0.000003 ppm", "0.04 ppm", "0.5 ppm", "2 ppm", "25 ppm"]
        cols = [BLUE_C, C2, C1, C3, C4]
        ys = [-2.1, -1.0, 0.1, 1.2, 2.3]
        boxes = VGroup(*[box(n, cols[i], SMALL, width=3.0).move_to([-3.6, ys[i], 0]) for i, n in enumerate(names)])
        boxes[0].shift(DOWN * 0.05)
        arrows = VGroup(*[Arrow(boxes[i].get_top(), boxes[i + 1].get_bottom(), buff=0.05, color=GREY_A, stroke_width=4,
                                max_tip_length_to_length_ratio=0.35) for i in range(4)])
        labs = VGroup(*[T(p, SMALL, RED_C).next_to(boxes[i], RIGHT, buff=0.4) for i, p in enumerate(ppm)])
        self.play(FadeIn(boxes[0]), FadeIn(labs[0]), run_time=0.6)
        self.caption("DDT in the water: a tiny 0.000003 ppm.", wait=0.3)
        self.caption("It is fat-soluble: stored in fat, not excreted.", color=RED_C, wait=0.3)

        cx = 3.3
        for i in range(1, 5):
            prey_n = 5
            prey = VGroup(*[Dot(radius=0.06 + 0.02 * i, color=cols[i - 1]) for _ in range(prey_n)]).arrange(RIGHT, buff=0.25)
            prey.move_to([cx + 1.2, ys[i] - 0.45, 0])
            self.play(GrowArrow(arrows[i - 1]), FadeIn(boxes[i]), run_time=0.5)
            tox = VGroup(*[Dot(p.get_center(), radius=0.035 + 0.01 * i, color=RED_C) for p in prey])
            self.play(FadeIn(prey), FadeIn(tox), run_time=0.3)
            self.play(prey.animate.move_to(boxes[i].get_center()).set_opacity(0),
                      tox.animate.arrange(RIGHT, buff=0.02).move_to(boxes[i].get_right() + LEFT * 0.3),
                      run_time=0.7)
            self.play(FadeOut(tox), FadeIn(labs[i], scale=1.3), run_time=0.4)
            if i == 1:
                self.caption("Each predator eats many prey and keeps their DDT.", wait=0.2)
        big = T("25 ÷ 0.000003 ≈ 8 million times", SMALL, HI).move_to([3.0, -1.3, 0])
        self.play(Indicate(labs[4], color=HI, scale_factor=1.3), FadeIn(big), run_time=1)
        self.caption("Concentration multiplies at every trophic level.", color=HI, wait=0.6)
        egg = VGroup(Ellipse(width=0.5, height=0.7, color=CHALK, stroke_width=1.5), T("thin eggshells", 24, C4)).arrange(RIGHT, buff=0.2)
        egg.move_to([3.0, -2.1, 0])
        self.play(FadeIn(egg), run_time=0.5)
        self.caption("Top predators suffer most: osprey eggs break.", color=C4, wait=1.3)
        self.ending("Which level of your food chain is highest?")
