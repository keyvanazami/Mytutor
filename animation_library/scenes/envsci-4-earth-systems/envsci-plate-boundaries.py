import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-plate-boundaries",
    "title": "Plate boundaries: divergent, convergent, transform",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 4: Earth Systems and Resources",
    "ced_topics": ["4.1"],
    "concept": "Plates move apart at divergent boundaries (seafloor spreading, mid-ocean ridges), collide at convergent boundaries (subduction, trenches, volcanoes, mountains) and slide past each other at transform boundaries (earthquakes)",
    "description": "Three side-by-side diagrams move: at a divergent boundary two plates pull apart and red magma rises into the gap to make new crust; at a convergent boundary a dense oceanic plate slides under a continental plate, a trench forms and a volcano rises; at a transform boundary (seen from above) two plates grind past each other and an earthquake star flashes on the fault.",
    "tags": ["plate tectonics", "divergent boundary", "convergent boundary", "transform boundary", "subduction", "seafloor spreading", "mid-ocean ridge", "volcanoes", "earthquakes", "San Andreas fault"],
    "aliases": ["what are the three types of plate boundaries", "what happens at a convergent boundary", "where do earthquakes and volcanoes happen"],
    "example": "mid-Atlantic ridge (divergent), Andes (convergent), San Andreas (transform)",
}


class EnvsciPlateBoundaries(BoardScene):
    def construct(self):
        self.title("Plate boundaries")
        cxs = [-4.6, 0, 4.6]
        names = [("divergent", C2), ("convergent", C3), ("transform", C1)]
        heads = VGroup(*[T(n, MID, c).move_to([x, 2.35, 0]) for x, (n, c) in zip(cxs, names)])
        seps = VGroup(*[DashedLine([x, 2.6, 0], [x, -2.6, 0], color=GREY_D) for x in (-2.3, 2.3)])
        self.play(FadeIn(heads), Create(seps), run_time=0.8)

        # divergent: plates move apart, magma fills the gap
        cx = cxs[0]
        lp = Rectangle(width=1.8, height=0.55, stroke_color=C2, fill_color=C2, fill_opacity=0.5).move_to([cx - 0.95, 0.3, 0])
        rp = lp.copy().move_to([cx + 0.95, 0.3, 0])
        mantle = Rectangle(width=4.2, height=1.6, stroke_width=0, fill_color="#6b2a1a", fill_opacity=0.6).move_to([cx, -0.75, 0])
        magma = Rectangle(width=0.1, height=0.55, stroke_width=0, fill_color=RED_C, fill_opacity=0.95).move_to([cx, 0.3, 0])
        up = Arrow([cx, -1.4, 0], [cx, -0.1, 0], buff=0, color=RED_C, stroke_width=6)
        self.play(FadeIn(mantle), FadeIn(lp), FadeIn(rp), run_time=0.5)
        self.play(lp.animate.shift(LEFT * 0.45), rp.animate.shift(RIGHT * 0.45), magma.animate.stretch_to_fit_width(1.0),
                  GrowArrow(up), GrowArrow(vec([cx - 0.95, 1.0, 0], [cx - 1.85, 1.0, 0], C2)), GrowArrow(vec([cx + 0.95, 1.0, 0], [cx + 1.85, 1.0, 0], C2)),
                  run_time=1.6)
        d_lab = T("new crust, ridge", 24, CHALK).move_to([cx, -2.0, 0])
        self.play(FadeIn(d_lab), run_time=0.4)
        self.caption("Divergent: plates pull apart; magma makes new crust.", color=C2, wait=0.6)

        # convergent: oceanic plate subducts under continental plate
        cx = cxs[1]
        mantle2 = mantle.copy().move_to([cx, -0.75, 0])
        cont = Rectangle(width=1.9, height=0.9, stroke_color=C3, fill_color=C3, fill_opacity=0.5).move_to([cx + 1.05, 0.45, 0])
        ocean = Rectangle(width=2.2, height=0.4, stroke_color=GREY_B, fill_color=GREY_B, fill_opacity=0.5).move_to([cx - 0.9, 0.2, 0])
        cl = T("continental", 20, CHALK).move_to(cont)
        ol = T("oceanic", 20, CHALK).move_to(ocean)
        self.play(FadeIn(mantle2), FadeIn(cont), FadeIn(ocean), FadeIn(cl), FadeIn(ol), run_time=0.5)
        slab = Polygon([cx - 2.0, 0.4, 0], [cx + 0.0, 0.4, 0], [cx + 1.2, -1.3, 0], [cx + 0.8, -1.5, 0], [cx - 0.2, 0.0, 0],
                       [cx - 2.0, 0.0, 0], stroke_color=GREY_B, fill_color=GREY_B, fill_opacity=0.5)
        volcano = Triangle(color=C3, fill_opacity=0.8).scale(0.45).move_to([cx + 1.1, 1.15, 0])
        lava = Arrow([cx + 1.0, -1.1, 0], [cx + 1.1, 0.8, 0], buff=0, color=RED_C, stroke_width=5)
        trench = T("trench", 22, CHALK).move_to([cx - 0.4, 0.75, 0])
        self.play(ReplacementTransform(ocean, slab), FadeOut(ol), GrowArrow(vec([cx - 1.9, 1.0, 0], [cx - 1.0, 1.0, 0], CHALK)), run_time=1.4)
        self.play(GrowArrow(lava), FadeIn(volcano, shift=UP * 0.3), FadeIn(trench), run_time=1)
        c_lab = T("subduction, volcanoes", 24, CHALK).move_to([cx, -2.0, 0])
        self.play(FadeIn(c_lab), run_time=0.4)
        self.caption("Convergent: dense ocean plate sinks; volcanoes form.", color=C3, wait=0.6)

        # transform: top view, plates slide past
        cx = cxs[2]
        top = Rectangle(width=3.6, height=1.0, stroke_color=C1, fill_color=C1, fill_opacity=0.4).move_to([cx, 0.85, 0])
        bot = Rectangle(width=3.6, height=1.0, stroke_color=GREY_B, fill_color=GREY_B, fill_opacity=0.4).move_to([cx, -0.2, 0])
        view = T("seen from above", 20, GREY_A).move_to([cx, 1.65, 0])
        self.play(FadeIn(top), FadeIn(bot), FadeIn(view), run_time=0.5)
        a1 = vec([cx - 0.5, 0.85, 0], [cx + 0.6, 0.85, 0], C1)
        a2 = vec([cx + 0.5, -0.2, 0], [cx - 0.6, -0.2, 0], CHALK)
        self.play(GrowArrow(a1), GrowArrow(a2), top.animate.shift(RIGHT * 0.35), bot.animate.shift(LEFT * 0.35), run_time=1.2)
        quake = Star(n=8, outer_radius=0.35, inner_radius=0.15, color=HI, fill_opacity=0.9).move_to([cx, 0.33, 0])
        self.play(FadeIn(quake, scale=0.3), Flash(quake, color=HI), run_time=0.8)
        t_lab = T("earthquakes", 24, CHALK).move_to([cx, -2.0, 0])
        self.play(FadeIn(t_lab), run_time=0.4)
        self.caption("Transform: plates slide past; earthquakes.", color=C1, wait=1.2)
        self.ending("Which way are the plates moving in your example?")
