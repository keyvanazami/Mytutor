import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-map-projections",
    "title": "Map projections and distortion: why Greenland looks huge on Mercator",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 1: Thinking Geographically",
    "ced_topics": ["1.1"],
    "concept": "Every flat map distorts the round Earth in shape, area, distance or direction; the Mercator projection keeps shapes and compass directions true (good for navigation) but stretches area more and more toward the poles, while equal-area projections keep area true but distort shape",
    "description": "A Mercator grid is drawn and identical circles (equal areas on the globe) are placed at the equator, 30°, 60° and 70° of latitude; as the projection is applied they swell to about 1.15×, 2× and 2.9× the width at the equator (4× area at 60°). A bar comparison then shows Greenland (about 2.2 million km²) against Africa (about 30.3 million km²), roughly 14 times larger even though they look similar on Mercator.",
    "tags": ["map projections", "Mercator projection", "distortion", "equal-area projection", "Gall-Peters", "Robinson projection", "conformal", "Greenland vs Africa", "area distortion", "latitude"],
    "aliases": ["why does Greenland look so big on maps", "what does the Mercator projection distort", "which map projection keeps area"],
    "example": "equal circles at 0°, 30°, 60°, 70°; Greenland 2.2 million km² vs Africa 30.3 million km²",
}


class HugeoMapProjections(BoardScene):
    def construct(self):
        self.title("Map projections distort")
        u = 6.4 / TAU  # screen units per radian (360° of longitude = 6.4 units)
        cx, cy = -2.6, -0.2

        def mer(lat):
            return np.log(np.tan(PI / 4 + np.radians(lat) / 2)) * u

        top, bot = cy + mer(72), cy - mer(72)
        grid = VGroup()
        for lon in range(-180, 181, 30):
            x = cx + np.radians(lon) * u
            grid.add(Line([x, bot, 0], [x, top, 0], color=GREY_D, stroke_width=1.5))
        for lat in (-60, -30, 0, 30, 60):
            y = cy + mer(lat)
            grid.add(Line([cx - 3.2, y, 0], [cx + 3.2, y, 0], color=GREY_C if lat else GREY_A, stroke_width=1.5))
        labs = VGroup(*[T(f"{abs(l)}°{'N' if l > 0 else ('S' if l < 0 else '')}", 20, GREY_A).next_to([cx - 3.2, cy + mer(l), 0], LEFT, buff=0.1)
                        for l in (-60, -30, 0, 30, 60)])
        self.play(Create(grid), FadeIn(labs), run_time=1.2)
        r0 = 0.24
        lats = [0, 30, 60, 70, -30, -60, -70]
        lons = [-120, 0, 120]
        same, stretched = VGroup(), VGroup()
        for lat in lats:
            for lon in lons:
                p = [cx + np.radians(lon) * u, cy + mer(lat), 0]
                same.add(Circle(radius=r0, color=HI, stroke_width=3).set_fill(HI, 0.35).move_to(p))
                stretched.add(Circle(radius=r0 / np.cos(np.radians(lat)), color=HI, stroke_width=3).set_fill(HI, 0.35).move_to(p))
        self.play(LaggedStart(*[FadeIn(c) for c in same], lag_ratio=0.03), run_time=1)
        self.caption("On the globe, these circles are all the same size.", wait=0.8)
        self.play(Transform(same, stretched), run_time=1.8)
        self.caption("Mercator stretches them toward the poles.", color=HI, wait=0.6)
        x0 = 1.4
        k = VGroup(T("60°: 2× wide, 4× area", 22, HI), T("70°: about 3× wide", 22, HI)).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        k.move_to([x0, 2.35, 0], aligned_edge=LEFT)
        self.play(FadeIn(k))
        self.wait(0.6)

        # true area comparison
        scale_ = 3.6 / 30.3
        g_bar = Rectangle(width=2.2 * scale_, height=0.45, stroke_width=0, fill_color=C1, fill_opacity=0.85)
        a_bar = Rectangle(width=30.3 * scale_, height=0.45, stroke_width=0, fill_color=C2, fill_opacity=0.85)
        g_lab = T("Greenland 2.2", SMALL, C1)
        a_lab = T("Africa 30.3", SMALL, C2)
        unit = T("true area, million km²", 22, GREY_A)
        x0 = 1.4
        unit.move_to([x0, 1.2, 0], aligned_edge=LEFT)
        g_lab.move_to([x0, 0.65, 0], aligned_edge=LEFT)
        g_bar.move_to([x0, 0.1, 0], aligned_edge=LEFT)
        a_lab.move_to([x0, -0.55, 0], aligned_edge=LEFT)
        a_bar.move_to([x0, -1.1, 0], aligned_edge=LEFT)
        self.play(FadeIn(unit), FadeIn(g_lab), FadeIn(a_lab), GrowFromEdge(g_bar, LEFT), GrowFromEdge(a_bar, LEFT), run_time=1.4)
        self.caption("Africa is about 14 times larger than Greenland.", color=C2, wait=1.2)
        notes = VGroup(T("Mercator: true shape and direction", 22, CHALK),
                       T("Equal-area maps: true size", 22, CHALK)).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        notes.move_to([x0, -2.0, 0], aligned_edge=LEFT)
        self.play(FadeIn(notes))
        self.caption("Every flat map trades one distortion for another.", wait=1.4)
        self.ending("What does the map in your question keep true?")
