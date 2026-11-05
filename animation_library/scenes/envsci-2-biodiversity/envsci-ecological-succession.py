import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-ecological-succession",
    "title": "Primary and secondary succession",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 2: The Living World: Biodiversity",
    "ced_topics": ["2.7"],
    "concept": "Primary succession starts on bare rock with no soil, where pioneer species like lichens and mosses build soil; secondary succession starts after a disturbance that leaves the soil, so it goes faster; both move toward a mature (climax) community",
    "description": "On bare rock, lichens and mosses appear and a brown soil layer starts to thicken; then grasses, shrubs, fast-growing pine trees and finally broadleaf trees take over (each replacing earlier stages) as the soil deepens. A fire then wipes out the plants but leaves the soil, and grasses return right away: secondary succession skips the soil-building step.",
    "tags": ["ecological succession", "primary succession", "secondary succession", "pioneer species", "lichens and mosses", "climax community", "soil formation", "disturbance", "forest fire", "mature community"],
    "aliases": ["what is the difference between primary and secondary succession", "what are pioneer species", "why is secondary succession faster"],
    "example": "bare rock → lichens/mosses → grasses → shrubs → pines → broadleaf forest; fire → secondary",
}


def tree(x, y, h, color, kind="pine"):
    trunk = Line([x, y, 0], [x, y + h * 0.35, 0], color="#8b5a2b", stroke_width=6)
    if kind == "pine":
        top = Triangle(color=color, fill_opacity=0.8).scale_to_fit_width(h * 0.55)
        top.stretch_to_fit_height(h * 0.75).move_to([x, y + h * 0.35 + h * 0.36, 0])
    else:
        top = Circle(radius=h * 0.33, color=color, fill_opacity=0.8).move_to([x, y + h * 0.35 + h * 0.3, 0])
    return VGroup(trunk, top)


class EnvsciEcologicalSuccession(BoardScene):
    def construct(self):
        self.title("Ecological succession")
        rock = Rectangle(width=12.6, height=0.7, stroke_width=0, fill_color=GREY_D, fill_opacity=1).move_to([0, -2.25, 0])
        rock_l = T("bare rock", 24, GREY_A).move_to(rock)
        self.play(FadeIn(rock), FadeIn(rock_l), run_time=0.8)
        self.caption("Primary succession: bare rock, no soil.", wait=0.6)

        base = rock.get_top()[1]
        depth = ValueTracker(0.02)
        soil = always_redraw(lambda: Rectangle(width=12.6, height=depth.get_value(), stroke_width=0,
                                               fill_color="#7a5230", fill_opacity=1)
                             .move_to([0, base + depth.get_value() / 2, 0]))
        self.add(soil)
        xs = np.linspace(-5.6, 5.6, 9)
        stages = [
            ("lichens, mosses", 0.15),
            ("grasses", 0.3),
            ("shrubs", 0.45),
            ("pines", 0.6),
            ("broadleaf forest", 0.75),
        ]
        stage_l = None
        plants = VGroup()

        def ground():
            return base + depth.get_value()

        for i, (name, d) in enumerate(stages):
            self.play(depth.animate.set_value(d), run_time=0.7)
            g = ground()
            if i == 0:
                new = VGroup(*[Ellipse(width=0.5, height=0.14, color=C2, fill_opacity=0.9).move_to([x, g + 0.07, 0]) for x in xs])
            elif i == 1:
                new = VGroup(*[VGroup(*[Line([x + dx, g, 0], [x + dx * 2, g + 0.45, 0], color=GREEN_C, stroke_width=4)
                                        for dx in (-0.12, 0, 0.12)]) for x in xs + 0.3])
            elif i == 2:
                new = VGroup(*[Circle(radius=0.35, color=GREEN_D, fill_opacity=0.85).move_to([x, g + 0.35, 0]) for x in xs[::2] + 0.15])
            elif i == 3:
                new = VGroup(*[tree(x, g, 2.0, GREEN_E) for x in xs[1::2]])
            else:
                new = VGroup(*[tree(x, g, 3.0, GREEN_B, "broad") for x in xs[::2] - 0.2])
            lab = T(name, MID, HI).move_to([0, 2.4, 0])
            anims = [FadeIn(new, shift=UP * 0.2), *([FadeOut(plants[i - 2])] if i >= 2 else []), (FadeIn(lab) if stage_l is None else ReplacementTransform(stage_l, lab))]
            self.play(*anims, run_time=0.8)
            stage_l = lab
            plants.add(new)
            if i == 0:
                self.caption("Pioneer species break rock and start soil.", color=C2, wait=0.5)
            elif i == 2:
                self.caption("Deeper soil lets bigger plants move in.", wait=0.3)
        self.caption("Mature (climax) community after centuries.", color=HI, wait=0.6)

        fire = VGroup(*[Triangle(color=RED_C, fill_opacity=0.9).scale(0.35).move_to([x, ground() + 0.4, 0]) for x in xs])
        fire_l = T("fire!", MID, RED_C).move_to([0, 2.4, 0])
        self.play(FadeIn(fire), ReplacementTransform(stage_l, fire_l), run_time=0.6)
        self.play(FadeOut(plants), FadeOut(fire), run_time=0.8)
        g = ground()
        regrow = VGroup(*[VGroup(*[Line([x + dx, g, 0], [x + dx * 2, g + 0.45, 0], color=GREEN_C, stroke_width=4)
                                   for dx in (-0.12, 0, 0.12)]) for x in xs + 0.3])
        sec = T("secondary: soil is still there", MID, C2).move_to([0, 2.4, 0])
        self.play(FadeIn(regrow, shift=UP * 0.2), ReplacementTransform(fire_l, sec), Indicate(soil, color=HI), run_time=1)
        self.caption("Secondary succession starts with soil, so it's faster.", color=C2, wait=1.6)
        self.ending("Is there soil at the start of your example?")
