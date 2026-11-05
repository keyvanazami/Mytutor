import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-buoyancy",
    "title": "Buoyant force: Archimedes' principle",
    "courses": ["AP Physics 1"],
    "unit": "Mech 8: Fluids",
    "ced_topics": ["8.3"],
    "concept": "A fluid pushes up on a submerged object with a buoyant force equal to the weight of the fluid it displaces, F_b = ρ_fluid V_displaced g, so a hanging object seems to weigh less in water",
    "description": "A 5 kg block of volume 0.002 m³ hangs from a spring scale reading 50 N and is lowered into water. As more of it goes under, the water level rises, an upward buoyant-force arrow grows with the submerged volume, and the scale reading drops. Fully under, F_b = 1000 × 0.002 × 10 = 20 N and the scale reads 50 − 20 = 30 N; going deeper changes nothing.",
    "tags": ["buoyant force", "Archimedes principle", "displaced fluid", "apparent weight", "rho V g", "spring scale in water", "submerged object", "floating and sinking", "upthrust", "fluid density"],
    "aliases": ["what is the buoyant force", "why does an object weigh less in water", "does buoyant force change with depth"],
    "example": "5 kg block, V = 0.002 m³, water 1000 kg/m³, g = 10 m/s²: F_b = 20 N, scale 50 N → 30 N",
}


class MechBuoyancy(BoardScene):
    def construct(self):
        self.title("Why things weigh less in water")
        lx, rx, bot = -5.6, -0.6, -2.6
        w0 = -0.4                       # water surface before
        bw, bh = 1.3, 1.0
        tank = VGroup(Line([lx, 1.0, 0], [lx, bot, 0]), Line([lx, bot, 0], [rx, bot, 0]), Line([rx, bot, 0], [rx, 1.0, 0])).set_color(GREY_B).set_stroke(width=4)
        rise = 0.35                     # level rise when fully under
        y = ValueTracker(1.3)           # block centre
        cx = (lx + rx) / 2

        def f_raw():
            # submerged fraction, solved with the rising level (simple fixed-point)
            f = 0.0
            for _ in range(6):
                lvl = w0 + rise * f
                f = min(max((lvl - (y.get_value() - bh / 2)) / bh, 0), 1)
            return f

        water = always_redraw(lambda: Rectangle(width=rx - lx, height=w0 + rise * f_raw() - bot, stroke_width=0, fill_color=BLUE_D,
                                                fill_opacity=0.45).move_to([cx, (w0 + rise * f_raw() + bot) / 2, 0]))
        blk = always_redraw(lambda: block(bw, bh, "5 kg", C3).move_to([cx, y.get_value(), 0]))
        scale_box = box("", GREY_B, width=1.4, height=0.5).move_to([cx, 2.55, 0])
        string = always_redraw(lambda: Line([cx, 2.3, 0], [cx, y.get_value() + bh / 2, 0], color=GREY_A, stroke_width=2))
        reading = always_redraw(lambda: T(f"{50 - 20 * f_raw():.0f} N", SMALL, HI).move_to(scale_box))
        self.play(Create(tank), FadeIn(water), FadeIn(scale_box), FadeIn(string), FadeIn(blk), FadeIn(reading), run_time=1.0)
        sc = 0.03
        Wv = always_redraw(lambda: vec([cx + bw / 2 + 0.3, y.get_value() + 0.5, 0], [cx + bw / 2 + 0.3, y.get_value() + 0.5 - 50 * sc, 0], C4, "mg", 24, label_dir=RIGHT, stroke_width=7))
        Bv = always_redraw(lambda: vec([cx - bw / 2 - 0.3, y.get_value() - 0.5, 0], [cx - bw / 2 - 0.3, y.get_value() - 0.5 + max(20 * f_raw(), 3) * sc, 0], C2, "F_b", 24, label_dir=LEFT, stroke_width=7)
                           if f_raw() > 0.01 else VGroup())
        legend = side_panel(T("weight mg = 50 N", SMALL, C4), T("buoyant force F_b", SMALL, C2), T("scale = mg − F_b", SMALL, HI),
                            center_x=3.6, width=5.0, top=2.6, buff=0.25)
        self.add(Wv, Bv)
        self.play(FadeIn(legend[0]))
        self.caption("In air the scale reads the full weight: 50 N.", wait=1.0)
        self.play(FadeIn(legend[1:]))
        self.caption("Lower it in: the scale reading drops.", wait=0.2)
        self.play(y.animate.set_value(-0.75), run_time=3.2, rate_func=linear)
        self.caption("Displaced water pushes up: F_b = ρ V g.", wait=1.4)
        calc = side_panel(T("F_b = 1000 × 0.002 × 10", SMALL, C2), T("= 20 N", SMALL, C2), T("scale: 50 − 20 = 30 N", SMALL, HI),
                          center_x=3.6, width=5.0, top=0.6, buff=0.25)
        self.play(Write(calc), run_time=1.4)
        self.caption("Fully under: F_b = weight of 0.002 m³ of water.", wait=1.4)
        self.play(y.animate.set_value(-1.1), run_time=1.0)
        self.caption("Deeper changes nothing: same displaced volume.", wait=1.6)
        self.ending("What volume of fluid does your object push aside?")
