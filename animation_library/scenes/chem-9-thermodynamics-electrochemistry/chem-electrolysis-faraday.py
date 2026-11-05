import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-electrolysis-faraday",
    "title": "Electrolysis and Faraday's law: current to grams",
    "courses": ["AP Chemistry"],
    "unit": "Chem 9: Thermodynamics and Electrochemistry",
    "ced_topics": ["9.8", "9.11"],
    "concept": "In an electrolytic cell an external source drives a nonfavorable reaction; the charge passed (q = It) divided by Faraday's constant gives moles of electrons, and the half-reaction's electron count converts that to moles and grams of product",
    "description": "A battery pushes electrons onto the cathode of a CuSO₄ cell; Cu²⁺ ions drift to the cathode and a copper layer builds up; beside it a chain of boxes converts 2.00 A × 1800 s = 3600 C, ÷ 96485 C/mol = 0.0373 mol e⁻, ÷ 2 e⁻ per Cu = 0.0187 mol Cu, × 63.55 g/mol = 1.19 g Cu.",
    "tags": ["electrolysis", "faraday's law", "electroplating", "electrolytic cell", "q = It", "faraday constant 96485", "moles of electrons", "mass deposited", "current and time", "cathode plating"],
    "aliases": ["how much copper is deposited", "how to use faraday's constant", "how do I convert amps and time to grams"],
    "example": "2.00 A for 30.0 min through Cu²⁺ → 3600 C → 0.0373 mol e⁻ → 0.0187 mol Cu → 1.19 g Cu",
}


class ChemElectrolysisFaraday(BoardScene):
    def construct(self):
        self.title("Electrolysis and Faraday's law")
        xc = -3.6
        bk = VGroup(Line([xc - 1.9, 0.4, 0], [xc - 1.9, -2.5, 0]), Line([xc - 1.9, -2.5, 0], [xc + 1.9, -2.5, 0]),
                    Line([xc + 1.9, -2.5, 0], [xc + 1.9, 0.4, 0])).set_color(GREY_A).set_stroke(width=4)
        sol = Rectangle(width=3.8, height=2.5, stroke_width=0, fill_color=BLUE_D, fill_opacity=0.35).move_to([xc, -1.25, 0])
        an = Rectangle(width=0.35, height=2.8, stroke_color=GREY_B, fill_color=GREY_B, fill_opacity=0.8).move_to([xc - 1.1, -0.9, 0])
        cat = Rectangle(width=0.35, height=2.8, stroke_color=GREY_B, fill_color=GREY_B, fill_opacity=0.8).move_to([xc + 1.1, -0.9, 0])
        th = ValueTracker(0.0)
        plate = always_redraw(lambda: Rectangle(width=max(th.get_value(), 0.01), height=2.0, stroke_width=0,
                                                fill_color=C3, fill_opacity=0.95)
                              .next_to([xc + 0.925, -1.4, 0], LEFT, buff=0))
        wire = VMobject(color=GREY_A, stroke_width=4).set_points_as_corners(
            [[xc - 1.1, 0.5, 0], [xc - 1.1, 2.0, 0], [xc - 0.35, 2.0, 0]])
        wire2 = VMobject(color=GREY_A, stroke_width=4).set_points_as_corners(
            [[xc + 0.35, 2.0, 0], [xc + 1.1, 2.0, 0], [xc + 1.1, 0.5, 0]])
        batt = VGroup(Line([xc - 0.15, 1.6, 0], [xc - 0.15, 2.4, 0], color=CHALK, stroke_width=5),
                      Line([xc + 0.15, 1.8, 0], [xc + 0.15, 2.2, 0], color=CHALK, stroke_width=8))
        bl = VGroup(T("+", 28, C3).move_to([xc - 0.45, 2.5, 0]), T("−", 28, C1).move_to([xc + 0.45, 2.5, 0]))
        labs = VGroup(T("anode", 26, GREY_A).next_to([xc - 1.1, 1.1, 0], LEFT, buff=0.15),
                      T("cathode", 26, C3).next_to([xc + 1.1, 1.1, 0], RIGHT, buff=0.15))
        self.play(Create(bk), FadeIn(sol), FadeIn(an), FadeIn(cat), Create(wire), Create(wire2), FadeIn(batt),
                  FadeIn(bl), FadeIn(labs), run_time=1.2)
        self.add(plate)
        self.caption("A battery forces a nonfavorable reaction.", wait=0.4)
        rng = np.random.default_rng(2)
        ions = VGroup(*[VGroup(Circle(0.2, color=BLUE_B).set_fill(BLUE_B, 0.6), T("2+", 16))
                        .move_to([rng.uniform(xc - 0.7, xc + 0.5), rng.uniform(-2.2, -0.3), 0]) for _ in range(7)])
        il = T("Cu²⁺", 26, BLUE_B).move_to([xc - 0.2, 0.05, 0])
        self.play(FadeIn(ions), FadeIn(il))
        es = VGroup(*[Dot(radius=0.07, color=HI) for _ in range(4)])
        ph = ValueTracker(0)
        def place(g):
            for i, d in enumerate(g):
                d.move_to(wire2.point_from_proportion((ph.get_value() + i / 4) % 1))
        es.add_updater(place)
        self.add(es)
        self.play(ph.animate.set_value(1.5), *[i.animate.move_to([xc + 0.75, -0.6 - 0.25 * k, 0]).scale(0.5).set_opacity(0)
                                               for k, i in enumerate(ions)],
                  th.animate.set_value(0.18), run_time=2.6, rate_func=linear)
        self.caption("Cu²⁺ + 2e⁻ → Cu: copper plates the cathode.", wait=0.4)
        steps = ["2.00 A × 1800 s = 3600 C", "÷ 96485 C/mol → 0.0373 mol e⁻", "÷ 2 e⁻ per Cu → 0.0187 mol Cu",
                 "× 63.55 g/mol → 1.19 g Cu"]
        g, boxes, arrows = flow(*steps, direction=DOWN, buff=0.55, colors=[C1, HI, C2, C3], size=28)
        g.move_to([3.15, 0.0, 0])
        if g.height > 5.2:
            g.scale_to_fit_height(5.2)
            g.move_to([3.15, 0.0, 0])
        cap = ["Charge: q = I × t = 2.00 A × 30.0 min.", "Faraday: 96485 C per mole of electrons.",
               "Use the half-reaction: 2 e⁻ per Cu atom.", "Molar mass turns moles into grams."]
        for i in range(4):
            anims = [FadeIn(boxes[i], shift=DOWN * 0.2), ph.animate.increment_value(0.8)]
            if i:
                anims.append(GrowArrow(arrows[i - 1]))
            self.play(*anims, run_time=0.8, rate_func=linear)
            self.caption(cap[i], wait=0.7)
        self.play(Indicate(boxes[3], color=HI), ph.animate.increment_value(0.6), run_time=1)
        es.clear_updaters()
        self.ending("How many electrons per ion in your half-reaction?")
