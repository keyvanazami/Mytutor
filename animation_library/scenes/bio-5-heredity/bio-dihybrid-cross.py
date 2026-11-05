import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-dihybrid-cross",
    "title": "Dihybrid cross: the 9:3:3:1 ratio",
    "courses": ["AP Biology"],
    "unit": "Bio 5: Heredity",
    "ced_topics": ["5.3"],
    "concept": "For two unlinked genes, independent assortment gives each heterozygous parent four equally likely gametes, so a dihybrid cross has 16 equally likely boxes and a 9:3:3:1 phenotype ratio; the same answer comes from multiplying the single-gene probabilities (product rule)",
    "description": "Pea plants RrYy × RrYy (R round, r wrinkled; Y yellow, y green). Each parent's four gametes RY, Ry, rY, ry label the rows and columns of a 4 × 4 Punnett square, the 16 genotypes fill in, the boxes are coloured by phenotype and counted: 9 round yellow, 3 round green, 3 wrinkled yellow, 1 wrinkled green. Then P(round and yellow) = 3/4 × 3/4 = 9/16 shows the product rule gives the same answer.",
    "tags": ["dihybrid cross", "9:3:3:1 ratio", "Punnett square 4x4", "independent assortment", "law of segregation", "product rule probability", "gametes", "Mendelian genetics", "genotype and phenotype", "pea plants round yellow"],
    "aliases": ["how to do a dihybrid Punnett square", "why is the ratio 9:3:3:1", "how to use the product rule in genetics"],
    "example": "RrYy × RrYy pea plants → 9 round yellow : 3 round green : 3 wrinkled yellow : 1 wrinkled green",
}

GAM = ["RY", "Ry", "rY", "ry"]


def geno(a, b):
    r = "".join(sorted(a[0] + b[0], key=lambda c: (c.islower(), c)))
    y = "".join(sorted(a[1] + b[1], key=lambda c: (c.islower(), c)))
    return r + y


def pheno(g):
    return ("R" in g, "Y" in g)


COLS = {(True, True): HI, (True, False): C2, (False, True): C3, (False, False): C1}


class BioDihybridCross(BoardScene):
    def construct(self):
        self.title("Dihybrid cross")
        cs = 1.08
        x0, y0 = -5.3, 2.0  # top-left corner of the grid
        cross = T("RrYy × RrYy", MID, CHALK).move_to([3.4, 2.45, 0])
        key = T("R round, r wrinkled · Y yellow, y green", 22, GREY_A).move_to([3.4, 1.95, 0])
        self.play(Write(cross), FadeIn(key))
        top = VGroup(*[T(g, SMALL, HI).move_to([x0 + cs * (j + 0.5), y0 + 0.32, 0]) for j, g in enumerate(GAM)])
        left = VGroup(*[T(g, SMALL, HI).move_to([x0 - 0.45, y0 - cs * (i + 0.5), 0]) for i, g in enumerate(GAM)])
        grid = VGroup(*[Square(cs, color=GREY_B, stroke_width=2).move_to([x0 + cs * (j + 0.5), y0 - cs * (i + 0.5), 0])
                        for i in range(4) for j in range(4)])
        self.play(Create(grid), run_time=0.8)
        self.play(LaggedStart(*[Write(t) for t in top], lag_ratio=0.15), LaggedStart(*[Write(t) for t in left], lag_ratio=0.15))
        self.caption("Each parent makes 4 gametes, each ¼ likely.", wait=0.8)

        cells = VGroup()
        for i in range(4):
            for j in range(4):
                g = geno(left[i].text, top[j].text)
                cells.add(T(g, 24).move_to(grid[i * 4 + j]))
        self.play(LaggedStart(*[FadeIn(c) for c in cells], lag_ratio=0.05), run_time=1.6)
        self.caption("16 equally likely boxes, one per gamete pair.", wait=0.8)

        fills = [grid[k].animate.set_fill(COLS[pheno(cells[k].text)], 0.45) for k in range(16)]
        self.play(LaggedStart(*fills, lag_ratio=0.04), run_time=1.4)
        rows = [("9", "round yellow", (True, True)), ("3", "round green", (True, False)),
                ("3", "wrinkled yellow", (False, True)), ("1", "wrinkled green", (False, False))]
        tally = VGroup()
        for n, name, ph in rows:
            sw = Square(0.4, color=COLS[ph], stroke_width=2).set_fill(COLS[ph], 0.6)
            tally.add(VGroup(sw, T(n, MID, COLS[ph]), T(name, SMALL)).arrange(RIGHT, buff=0.25))
        tally.arrange(DOWN, aligned_edge=LEFT, buff=0.22).move_to([3.4, 0.15, 0])
        for k, (n, name, ph) in enumerate(rows):
            boxes = [grid[q] for q in range(16) if pheno(cells[q].text) == ph]
            self.play(FadeIn(tally[k]), *[Indicate(b, color=COLS[ph], scale_factor=1.08) for b in boxes], run_time=0.7)
        self.caption("Group by phenotype: 9 : 3 : 3 : 1.", wait=1.0)
        prod = T("P(round, yellow) = ¾ × ¾ = 9/16", MID, HI).move_to([3.3, -1.95, 0])
        fit_width(prod, 6.4)
        self.play(Write(prod))
        self.caption("Same answer, one gene at a time: ¾ × ¾ = 9/16.", wait=1.4)
        self.ending("Can you split your cross into one gene at a time?")
