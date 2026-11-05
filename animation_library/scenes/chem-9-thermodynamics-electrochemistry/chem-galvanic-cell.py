import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-galvanic-cell",
    "title": "Galvanic cell: electron flow, salt bridge and E°cell",
    "courses": ["AP Chemistry"],
    "unit": "Chem 9: Thermodynamics and Electrochemistry",
    "ced_topics": ["9.8", "9.9"],
    "concept": "In a galvanic cell oxidation happens at the anode and reduction at the cathode; electrons flow through the wire from anode to cathode, salt-bridge ions keep each half-cell neutral, and a positive E°cell = E°cathode − E°anode means ΔG° = −nFE° < 0",
    "description": "A Zn | Zn²⁺ beaker and a Cu | Cu²⁺ beaker are joined by a wire through a voltmeter and by a salt bridge; electrons stream through the wire from the zinc anode to the copper cathode while the zinc strip thins and the copper strip thickens; anions drift through the bridge toward the anode and cations toward the cathode; the voltmeter reads 1.10 V from 0.34 − (−0.76), and ΔG° = −2 × 96485 × 1.10 ≈ −212 kJ/mol.",
    "tags": ["galvanic cell", "voltaic cell", "anode", "cathode", "electron flow", "salt bridge", "cell potential", "E cell", "Zn Cu cell", "oxidation at anode reduction at cathode"],
    "aliases": ["which way do electrons flow in a galvanic cell", "what does the salt bridge do", "how to calculate standard cell potential"],
    "example": "Zn/Cu cell: E° = 0.34 − (−0.76) = 1.10 V, ΔG° = −212 kJ/mol",
}


class ChemGalvanicCell(BoardScene):
    def construct(self):
        self.title("Galvanic cell")
        def beaker(xc, col):
            b = VGroup(Line([xc - 1.4, 0.2, 0], [xc - 1.4, -2.5, 0]), Line([xc - 1.4, -2.5, 0], [xc + 1.4, -2.5, 0]),
                       Line([xc + 1.4, -2.5, 0], [xc + 1.4, 0.2, 0])).set_color(GREY_A).set_stroke(width=4)
            sol = Rectangle(width=2.8, height=2.2, stroke_width=0, fill_color=col, fill_opacity=0.35).move_to([xc, -1.4, 0])
            return b, sol
        bl, sl = beaker(-3.4, GREY_D)
        br, sr = beaker(3.4, BLUE_D)
        zw, cw = ValueTracker(0.5), ValueTracker(0.5)
        zn = always_redraw(lambda: Rectangle(width=zw.get_value(), height=2.8, stroke_color=GREY_B, stroke_width=2,
                                             fill_color=GREY_B, fill_opacity=0.9).move_to([-3.9, -0.7, 0]))
        cu = always_redraw(lambda: Rectangle(width=cw.get_value(), height=2.8, stroke_color=C3, stroke_width=2,
                                             fill_color=C3, fill_opacity=0.9).move_to([3.9, -0.7, 0]))
        lz = T("Zn²⁺", 26, CHALK).move_to([-2.9, -2.05, 0])
        lc = T("Cu²⁺", 26, CHALK).move_to([2.9, -2.05, 0])
        self.play(Create(bl), Create(br), FadeIn(sl), FadeIn(sr), FadeIn(zn), FadeIn(cu), FadeIn(lz), FadeIn(lc), run_time=1)
        path = VMobject(color=GREY_A, stroke_width=4).set_points_as_corners(
            [[-3.9, 0.7, 0], [-3.9, 2.2, 0], [3.9, 2.2, 0], [3.9, 0.7, 0]])
        vm = VGroup(Circle(radius=0.42, color=HI, stroke_width=3).set_fill(BOARD, 1), T("V", 30, HI)).move_to([0, 2.2, 0])
        bridge = VMobject(color=GREY_B, stroke_width=26, stroke_opacity=0.5).set_points_as_corners(
            [[-2.5, -1.2, 0], [-2.5, 0.8, 0], [2.5, 0.8, 0], [2.5, -1.2, 0]])
        bridl = T("salt bridge", 24, GREY_A).move_to([0, 1.25, 0])
        self.play(Create(path), FadeIn(vm), Create(bridge), FadeIn(bridl), run_time=1)
        an = VGroup(T("Zn anode", 26, GREY_B), T("oxidation", 26, GREY_B)).arrange(DOWN, buff=0.08).move_to([-5.75, 1.2, 0])
        ca = VGroup(T("Cu cathode", 26, C3), T("reduction", 26, C3)).arrange(DOWN, buff=0.08).move_to([5.75, 1.2, 0])
        self.play(FadeIn(an))
        self.caption("Anode: Zn → Zn²⁺ + 2e⁻ (oxidation).", wait=0.4)
        es = VGroup(*[Dot(radius=0.08, color=HI) for _ in range(8)])
        ph = ValueTracker(0)
        def place(g):
            for i, d in enumerate(g):
                d.move_to(path.point_from_proportion((ph.get_value() + i / 8) % 1))
        es.add_updater(place)
        el = T("e⁻ →", 28, HI).move_to([-1.8, 2.6, 0])
        self.add(es)
        self.play(FadeIn(el), ph.animate.set_value(0.6), zw.animate.set_value(0.42), cw.animate.set_value(0.56),
                  run_time=2.0, rate_func=linear)
        self.caption("Electrons flow through the wire to the cathode.", wait=0.2)
        self.play(FadeIn(ca), ph.animate.set_value(1.2), zw.animate.set_value(0.34), cw.animate.set_value(0.62),
                  run_time=2.0, rate_func=linear)
        self.caption("Cathode: Cu²⁺ + 2e⁻ → Cu, the copper grows.", wait=0.2)
        neg = VGroup(Circle(0.17, color=C1).set_fill(C1, 0.6), T("−", 24)).move_to([1.6, 0.8, 0])
        pos = VGroup(Circle(0.17, color=C4).set_fill(C4, 0.6), T("+", 24)).move_to([-1.6, 0.8, 0])
        self.play(FadeIn(neg), FadeIn(pos), run_time=0.4)
        self.play(neg.animate.move_to([-1.6, 0.8, 0]), pos.animate.move_to([1.6, 0.8, 0]), ph.animate.set_value(1.8),
                  zw.animate.set_value(0.28), cw.animate.set_value(0.68), run_time=2.0, rate_func=linear)
        self.caption("Bridge: anions to the anode, cations to the cathode.", wait=0.2)
        vr = T("1.10 V", 28, HI).next_to(vm, RIGHT, buff=0.15).shift(UP * 0.4)
        self.play(FadeIn(vr), ph.animate.set_value(2.3), run_time=1.4, rate_func=linear)
        self.caption("E°cell = 0.34 − (−0.76) = +1.10 V", wait=0.2)
        self.play(ph.animate.set_value(2.9), run_time=1.4, rate_func=linear)
        self.caption("E° > 0, so ΔG° = −nFE° = −212 kJ/mol < 0.", wait=0.4)
        self.play(ph.animate.set_value(3.4), run_time=1.2, rate_func=linear)
        es.clear_updaters()
        self.ending("Which electrode is oxidized in your cell?")
