import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-el-nino",
    "title": "El Niño: weak trade winds shift warm water east",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 4: Earth Systems and Resources",
    "ced_topics": ["4.9"],
    "concept": "Normally the trade winds push warm surface water west across the Pacific, so cold nutrient-rich water upwells off South America; in El Niño the trade winds weaken, warm water spreads east, upwelling is suppressed, fisheries off Peru decline and rainfall shifts east",
    "description": "A cross-section of the Pacific from Indonesia/Australia to South America: in normal years trade wind arrows blow west, a red warm-water layer piles up on the west side under rain clouds, and blue upwelling arrows bring cold water up off Peru. Then the wind arrows shrink, the warm layer flattens and spreads east, the upwelling arrows fade, the fish disappear and the rain cloud moves over South America.",
    "tags": ["El Niño", "ENSO", "El Niño-Southern Oscillation", "La Niña", "trade winds", "upwelling", "Pacific Ocean", "warm water", "fisheries decline", "rainfall patterns"],
    "aliases": ["what happens during El Niño", "why does El Niño hurt fishing in Peru", "what is the difference between El Niño and La Niña"],
    "example": "Pacific: Indonesia/Australia (west) to Peru (east)",
}


class EnvsciElNino(BoardScene):
    def construct(self):
        self.title("El Niño")
        sea = Rectangle(width=10.6, height=3.2, stroke_width=0, fill_color=BLUE_E, fill_opacity=0.7).move_to([0, -0.95, 0])
        west = Polygon([-6.6, 0.8, 0], [-5.3, 0.8, 0], [-5.3, -2.55, 0], [-6.6, -2.55, 0], color=GREY_B, fill_color="#7a5230", fill_opacity=0.9)
        east = Polygon([5.3, 1.3, 0], [6.6, 1.3, 0], [6.6, -2.55, 0], [5.3, -2.55, 0], color=GREY_B, fill_color="#7a5230", fill_opacity=0.9)
        wl = T("Indonesia,\nAustralia", 20, CHALK).move_to([-5.95, -0.5, 0])
        el = T("Peru", 22, CHALK).move_to([5.95, -0.5, 0])
        self.play(FadeIn(sea), FadeIn(west), FadeIn(east), FadeIn(wl), FadeIn(el), run_time=0.8)
        mode = T("normal year", MID, CHALK).move_to([0, 2.45, 0])
        self.play(FadeIn(mode), run_time=0.3)

        def warm(w_left, w_right):
            top = 0.62
            return Polygon([-5.3, top, 0], [5.3, top, 0], [5.3, top - w_right, 0], [-5.3, top - w_left, 0],
                           stroke_width=0, fill_color=RED_C, fill_opacity=0.8)

        layer = warm(1.6, 0.15)
        wlab = T("warm water", 24, CHALK).move_to([-3.2, 0.05, 0])
        winds = VGroup(*[Arrow([x + 1.2, 1.3, 0], [x - 1.0, 1.3, 0], buff=0, color=CHALK, stroke_width=6) for x in (-2.2, 0.8, 3.6)])
        wnd = T("trade winds", 24, CHALK).move_to([0.6, 1.75, 0])
        self.play(LaggedStart(*[GrowArrow(a) for a in winds], lag_ratio=0.2), FadeIn(wnd), run_time=1)
        self.play(GrowFromEdge(layer, LEFT), FadeIn(wlab), run_time=1.2)
        self.caption("Trade winds push warm surface water west.", wait=0.4)
        cloud = VGroup(*[Circle(radius=r, color=GREY_A, fill_opacity=0.9).shift(RIGHT * dx) for r, dx in ((0.3, -0.4), (0.4, 0), (0.3, 0.4))])
        cloud.move_to([-4.2, 2.0, 0])
        rain = VGroup(*[Line([x, 1.6, 0], [x - 0.08, 1.05, 0], color=C1, stroke_width=3) for x in np.linspace(-4.7, -3.7, 4)])
        self.play(FadeIn(cloud), FadeIn(rain), run_time=0.6)
        ups = VGroup(*[Arrow([x, -2.3, 0], [x + 0.25, 0.2, 0], buff=0, color=C1, stroke_width=6) for x in (3.9, 4.6)])
        ul = T("upwelling", 24, C1).move_to([3.0, -1.6, 0])
        fish = VGroup(*[VGroup(Ellipse(width=0.35, height=0.18, color=HI, fill_opacity=1),
                               Triangle(color=HI, fill_opacity=1).scale(0.09).rotate(-PI / 2).shift(RIGHT * 0.22)).move_to([x, y, 0])
                        for x, y in ((3.8, -0.2), (4.4, -0.55), (4.9, -0.1))])
        self.play(LaggedStart(*[GrowArrow(a) for a in ups], lag_ratio=0.3), FadeIn(ul), run_time=1)
        self.play(FadeIn(fish), run_time=0.5)
        self.caption("Cold, nutrient-rich water upwells off Peru: fish.", color=C1, wait=0.6)

        mode2 = T("El Niño year", MID, C3).move_to(mode)
        weak = VGroup(*[Arrow([x + 0.35, 1.3, 0], [x - 0.15, 1.3, 0], buff=0, color=CHALK, stroke_width=4) for x in (-2.2, 0.8, 3.6)])
        self.play(ReplacementTransform(mode, mode2), ReplacementTransform(winds, weak), run_time=0.8)
        self.caption("El Niño: the trade winds weaken.", color=C3, wait=0.3)
        self.play(Transform(layer, warm(0.75, 0.75)), wlab.animate.move_to([0.6, 0.25, 0]),
                  FadeOut(ups), FadeOut(ul), FadeOut(fish, shift=DOWN * 0.3), run_time=1.8)
        self.caption("Warm water spreads east; upwelling stops.", color=RED_C, wait=0.3)
        self.play(VGroup(cloud, rain).animate.move_to([4.0, 1.6, 0]), run_time=1.2)
        self.caption("Fisheries crash; rain shifts to South America.", color=C3, wait=1.4)
        self.ending("Which way are the winds and warm water moving in your case?")
