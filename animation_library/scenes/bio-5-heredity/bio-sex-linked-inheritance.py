import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-sex-linked-inheritance",
    "title": "X-linked recessive inheritance",
    "courses": ["AP Biology"],
    "unit": "Bio 5: Heredity",
    "ced_topics": ["5.4"],
    "concept": "A gene on the X chromosome has no partner allele on the Y, so males (XY) show whichever allele their single X carries, which they always get from their mother; X-linked recessive traits therefore appear far more often in males",
    "description": "Red-green colour blindness (b, recessive, on the X). A carrier mother XᴮXᵇ and a father with normal vision XᴮY: her X's and his X and Y slide into a 2 × 2 Punnett square, the four children fill in (XᴮXᴮ, XᴮY, XᵇXᴮ, XᵇY), and the XᵇY son is highlighted as colour-blind. The results: no daughters affected (half are carriers) and half of the sons affected.",
    "tags": ["sex-linked inheritance", "X-linked recessive", "colorblindness Punnett square", "carrier female", "hemizygous male", "sons inherit X from mother", "sex chromosomes", "non-Mendelian inheritance", "pedigree X-linked", "hemophilia"],
    "aliases": ["why are X-linked traits more common in males", "how to do a sex-linked Punnett square", "can a carrier mother have a colorblind son"],
    "example": "carrier mother XᴮXᵇ × normal father XᴮY → 1/2 of sons colour-blind, 0 daughters affected",
}


def xa(allele, size=MID, color=CHALK):
    """X with a superscript allele."""
    x = T("X", size, color)
    sup = T(allele, int(size * 0.62), C3 if allele == "b" else C2)
    sup.next_to(x, RIGHT, buff=0.03).align_to(x, UP).shift(UP * 0.08)
    return VGroup(x, sup)


def yc(size=MID):
    return T("Y", size, C1)


class BioSexLinkedInheritance(BoardScene):
    def construct(self):
        self.title("X-linked recessive traits")
        mom = VGroup(T("mother", SMALL, GREY_A), xa("B"), xa("b"), T("carrier", SMALL, C3)).arrange(RIGHT, buff=0.15)
        dad = VGroup(T("father", SMALL, GREY_A), xa("B"), yc()).arrange(RIGHT, buff=0.15)
        mom.move_to([-3.4, 2.45, 0])
        dad.move_to([3.4, 2.45, 0])
        self.play(Write(mom), Write(dad))
        self.caption("Color blindness allele b is on the X chromosome.", wait=0.8)
        self.caption("Y carries no copy of this gene.", wait=0.6)

        cs = 1.35
        x0, y0 = -3.1, 1.25
        grid = VGroup(*[Square(cs, color=GREY_B, stroke_width=2).move_to([x0 + cs * (j + 0.5), y0 - cs * (i + 0.5), 0])
                        for i in range(2) for j in range(2)])
        self.play(Create(grid), run_time=0.7)
        rows = [xa("B"), xa("b")]
        cols = [xa("B"), yc()]
        for i, r in enumerate(rows):
            r.move_to([x0 - 0.55, y0 - cs * (i + 0.5), 0])
        for j, c in enumerate(cols):
            c.move_to([x0 + cs * (j + 0.5), y0 + 0.4, 0])
        self.play(TransformFromCopy(mom[1], rows[0]), TransformFromCopy(mom[2], rows[1]), run_time=1.0)
        self.play(TransformFromCopy(dad[1], cols[0]), TransformFromCopy(dad[2], cols[1]), run_time=1.0)
        self.caption("Each child gets one X from mom; sons get dad's Y.", wait=0.6)

        kids = VGroup()
        for i in range(2):
            for j in range(2):
                a = xa("B" if i == 0 else "b", SMALL)
                b = xa("B", SMALL) if j == 0 else yc(SMALL)
                kids.add(VGroup(a, b).arrange(RIGHT, buff=0.08).move_to(grid[i * 2 + j]))
        self.play(LaggedStart(*[FadeIn(k, scale=0.7) for k in kids], lag_ratio=0.2), run_time=1.2)
        tags = ["daughter", "son", "carrier", "colorblind"]
        tl = VGroup(*[T(t, 20, C3 if t in ("carrier", "colorblind") else GREY_A).next_to(kids[k], DOWN, buff=0.12)
                      for k, t in enumerate(tags)])
        self.play(FadeIn(tl))
        self.play(grid[3].animate.set_fill(C3, 0.45), grid[2].animate.set_fill(HI, 0.15))
        self.caption("A son has one X, so a single b shows.", wait=0.8)

        res = side_panel(T("daughters:", SMALL, CHALK), T("0 affected, ½ carriers", SMALL, HI),
                         T("sons:", SMALL, CHALK), T("½ colorblind", SMALL, C3), center_x=3.7, width=5.0, top=1.4,
                         buff=0.2)
        bar_d = VGroup(Rectangle(width=2.0, height=0.3, stroke_width=0).set_fill(C2, 0.7),
                       Rectangle(width=2.0, height=0.3, stroke_width=0).set_fill(HI, 0.7)).arrange(RIGHT, buff=0)
        bar_s = VGroup(Rectangle(width=2.0, height=0.3, stroke_width=0).set_fill(C2, 0.7),
                       Rectangle(width=2.0, height=0.3, stroke_width=0).set_fill(C3, 0.7)).arrange(RIGHT, buff=0)
        bar_d.next_to(res[1], DOWN, buff=0.12, aligned_edge=LEFT)
        res[2].next_to(bar_d, DOWN, buff=0.3, aligned_edge=LEFT)
        res[3].next_to(res[2], DOWN, buff=0.15, aligned_edge=LEFT)
        bar_s.next_to(res[3], DOWN, buff=0.12, aligned_edge=LEFT)
        self.play(Write(res[0]), Write(res[1]), GrowFromEdge(bar_d, LEFT))
        self.play(Write(res[2]), Write(res[3]), GrowFromEdge(bar_s, LEFT))
        self.caption("Half the sons are colorblind; no daughters are.", wait=1.4)
        self.ending("Which parent passed the X in your problem?")
