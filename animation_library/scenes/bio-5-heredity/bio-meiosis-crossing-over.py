import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-meiosis-crossing-over",
    "title": "Meiosis and crossing over",
    "courses": ["AP Biology"],
    "unit": "Bio 5: Heredity",
    "ced_topics": ["5.1", "5.2"],
    "concept": "In meiosis I homologous chromosomes pair, exchange segments by crossing over between non-sister chromatids, and separate (diploid to haploid); in meiosis II sister chromatids separate, giving four genetically different haploid cells",
    "description": "One homologous pair, a blue (from one parent) and a red (from the other) chromosome, each already made of two sister chromatids. The homologs pair up, the two inner non-sister chromatids cross and swap their tips. Meiosis I pulls the homologs into two cells; meiosis II splits the sisters into four cells: two parental chromatids (all blue, all red) and two recombinant ones (blue with a red tip, red with a blue tip).",
    "tags": ["meiosis", "crossing over", "homologous chromosomes", "synapsis", "non-sister chromatids", "recombinant chromosomes", "meiosis I vs meiosis II", "haploid gametes", "genetic variation", "prophase I"],
    "aliases": ["what is crossing over", "how does meiosis make genetic variation", "difference between meiosis I and meiosis II"],
    "example": "one homologous pair (blue and red), one crossover → 2 parental + 2 recombinant gametes",
}


def chromatid(body, tip):
    b = RoundedRectangle(width=0.25, height=1.35, corner_radius=0.09, stroke_width=0).set_fill(body, 1)
    t = RoundedRectangle(width=0.25, height=0.65, corner_radius=0.09, stroke_width=0).set_fill(tip, 1)
    t.next_to(b, UP, buff=0.02)
    return VGroup(t, b)


class BioMeiosisCrossingOver(BoardScene):
    def construct(self):
        self.title("Meiosis and crossing over")
        cell = Circle(radius=1.75, color=GREY_A, stroke_width=3).set_fill(GREY_E, 0.3).move_to([0, 0.3, 0])
        b1, b2 = chromatid(C1, C1), chromatid(C1, C1)
        r1, r2 = chromatid(C3, C3), chromatid(C3, C3)
        y = 0.3
        for m, x in ((b1, -1.05), (b2, -0.78), (r1, 0.78), (r2, 1.05)):
            m.move_to([x, y, 0])
        lab = T("2n: one homologous pair shown", SMALL, GREY_A).move_to([0, -1.85, 0])
        self.play(FadeIn(cell), FadeIn(VGroup(b1, b2, r1, r2)), Write(lab), run_time=1.0)
        self.caption("Each homolog is two identical sister chromatids.", wait=0.8)
        self.play(*[m.animate.move_to([x, y, 0]) for m, x in ((b1, -0.4), (b2, -0.135), (r1, 0.135), (r2, 0.4))],
                  run_time=1.0)
        self.caption("Prophase I: the homologs pair up side by side.", wait=0.6)

        ty = b2[0].get_bottom()[1]
        cross = VGroup(Line([-0.3, ty + 0.3, 0], [0.3, ty - 0.3, 0], color=HI, stroke_width=4),
                       Line([-0.3, ty - 0.3, 0], [0.3, ty + 0.3, 0], color=HI, stroke_width=4))
        self.play(Create(cross))
        self.play(b2[0].animate.set_fill(C3, 1), r1[0].animate.set_fill(C1, 1), run_time=1.0)
        self.play(FadeOut(cross))
        self.caption("Crossing over: non-sister chromatids swap pieces.", wait=1.0)

        cl = Circle(radius=1.3, color=GREY_A, stroke_width=3).set_fill(GREY_E, 0.3).move_to([-3.2, 0.3, 0])
        cr = cl.copy().move_to([3.2, 0.3, 0])
        self.play(ReplacementTransform(cell, VGroup(cl, cr)), FadeOut(lab),
                  b1.animate.move_to([-3.335, y, 0]), b2.animate.move_to([-3.065, y, 0]),
                  r1.animate.move_to([3.065, y, 0]), r2.animate.move_to([3.335, y, 0]), run_time=1.3)
        nl = VGroup(T("n", MID, HI).next_to(cl, DOWN, buff=0.15), T("n", MID, HI).next_to(cr, DOWN, buff=0.15))
        self.play(Write(nl))
        self.caption("Meiosis I: homologs separate, 2n → n.", wait=0.8)

        xs = [-5.1, -1.7, 1.7, 5.1]
        cells4 = VGroup(*[Circle(radius=0.95, color=GREY_A, stroke_width=3).set_fill(GREY_E, 0.3).move_to([x, 0.3, 0])
                          for x in xs])
        self.play(ReplacementTransform(VGroup(cl, cr), cells4), FadeOut(nl),
                  *[m.animate.scale(0.75).move_to([x, y, 0]) for m, x in zip((b1, b2, r1, r2), xs)], run_time=1.3)
        self.caption("Meiosis II: sister chromatids separate.", wait=0.6)
        names = ["parental", "recombinant", "recombinant", "parental"]
        labs = VGroup(*[T(n, SMALL, HI if "re" in n[:2] else GREY_A).next_to(c, DOWN, buff=0.2)
                        for n, c in zip(names, cells4)])
        self.play(LaggedStart(*[Write(l) for l in labs], lag_ratio=0.2), Indicate(b2), Indicate(r1))
        self.caption("Four haploid cells, all different.", wait=1.4)
        self.ending("Which step makes the variation in your problem?")
