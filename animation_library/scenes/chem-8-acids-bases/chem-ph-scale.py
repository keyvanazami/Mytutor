import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-ph-scale",
    "title": "The pH scale: each unit is a factor of 10",
    "courses": ["AP Chemistry"],
    "unit": "Chem 8: Acids and Bases",
    "ced_topics": ["8.1", "8.2"],
    "concept": "pH = −log[H₃O⁺], so each pH unit is a tenfold change in hydronium concentration; for strong acids [H₃O⁺] equals the acid concentration, and at 25 °C pH + pOH = 14.00",
    "description": "A beaker of 0.010 M HCl is drawn with many H₃O⁺ dots and a marker at pH 2.00 on a 0-14 scale; diluting it tenfold leaves one tenth of the dots and slides the marker to pH 3.00; then 0.010 M NaOH gets pOH = 2.00, so pH = 14.00 − 2.00 = 12.00, and its marker lands on the basic side.",
    "tags": ["pH", "pOH", "pH = -log[H3O+]", "logarithm", "strong acid", "strong base", "dilution pH", "factor of 10", "pH + pOH = 14", "hydronium concentration"],
    "aliases": ["how do I calculate pH", "what happens to pH when you dilute an acid 10 times", "how to find pH of a strong base"],
    "example": "0.010 M HCl → pH 2.00; diluted 10× → pH 3.00; 0.010 M NaOH → pOH 2.00, pH 12.00",
}


class ChemPhScale(BoardScene):
    def construct(self):
        self.title("The pH scale")
        nl = NumberLine(x_range=[0, 14, 1], length=12.0, color=GREY_B, include_tip=False, stroke_width=3).move_to([0, -1.55, 0])
        bar = VGroup(*[Rectangle(width=12 / 14, height=0.22, stroke_width=0,
                                 fill_color=interpolate_color(ManimColor(RED_C), ManimColor(BLUE_C), i / 13), fill_opacity=0.7)
                       .move_to(nl.n2p(i + 0.5) + DOWN * 0.0) for i in range(14)])
        nums = VGroup(*[T(str(v), 22, GREY_A).next_to(nl.n2p(v), DOWN, buff=0.2) for v in range(15)])
        tags = VGroup(T("acidic", 26, RED_B).move_to(nl.n2p(2.5) + DOWN * 0.9),
                      T("neutral", 26, GREEN_B).move_to(nl.n2p(7) + DOWN * 0.9),
                      T("basic", 26, BLUE_B).move_to(nl.n2p(11.5) + DOWN * 0.9))
        self.play(FadeIn(bar), Create(nl), FadeIn(nums), FadeIn(tags), run_time=1)
        bk = VGroup(Line([-6.0, 2.4, 0], [-6.0, -0.6, 0]), Line([-6.0, -0.6, 0], [-3.0, -0.6, 0]),
                    Line([-3.0, -0.6, 0], [-3.0, 2.4, 0])).set_color(GREY_A).set_stroke(width=4)
        rng = np.random.default_rng(5)
        dots = VGroup(*[Dot([rng.uniform(-5.8, -3.2), rng.uniform(-0.4, 2.1), 0], radius=0.07, color=C3) for _ in range(40)])
        self.play(Create(bk), LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.02), run_time=1.2)
        mk = Triangle(color=HI, fill_opacity=1).scale(0.2).rotate(PI).move_to(nl.n2p(2) + UP * 0.45)
        p = side_panel(T("pH = −log[H₃O⁺]", MID, HI), T("[H₃O⁺] = 0.010 M = 10⁻²", MID, C3),
                       T("pH = 2.00", BIG, HI), center_x=2.2, width=6.4, top=2.6, buff=0.25)
        self.play(Write(p[0]), Write(p[1]), run_time=1.2)
        self.play(Write(p[2]), FadeIn(mk, shift=DOWN * 0.3))
        self.caption("0.010 M HCl: [H₃O⁺] = 10⁻² M, so pH = 2.00.", wait=0.8)
        keep = dots[:4]
        p2 = side_panel(T("pH = −log[H₃O⁺]", MID, HI), T("[H₃O⁺] = 0.0010 M = 10⁻³", MID, C3),
                        T("pH = 3.00", BIG, HI), center_x=2.2, width=6.4, top=2.6, buff=0.25)
        self.play(FadeOut(dots[4:]), keep.animate.scale(1.0), Transform(p[1], p2[1]), Transform(p[2], p2[2]),
                  mk.animate.move_to(nl.n2p(3) + UP * 0.45), run_time=1.6)
        self.caption("Dilute 10×: one tenth the H₃O⁺, pH goes up by 1.", wait=1.0)
        self.caption("One pH unit = a factor of 10 in [H₃O⁺].", wait=0.8)
        mk2 = Triangle(color=BLUE_B, fill_opacity=1).scale(0.2).rotate(PI).move_to(nl.n2p(12) + UP * 0.45)
        b = VGroup(T("0.010 M NaOH: pOH = 2.00", MID, BLUE_B), T("pH = 14.00 − 2.00 = 12.00", MID, BLUE_B)
                   ).arrange(DOWN, aligned_edge=LEFT, buff=0.2).next_to(p, DOWN, buff=0.35, aligned_edge=LEFT)
        self.play(Write(b), FadeIn(mk2, shift=DOWN * 0.3), run_time=1.4)
        self.caption("At 25 °C, pH + pOH = 14.00.", wait=1.4)
        self.ending("Is your solution's [H₃O⁺] above or below 10⁻⁷ M?")
