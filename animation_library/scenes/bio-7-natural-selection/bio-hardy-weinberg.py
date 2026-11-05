import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-hardy-weinberg",
    "title": "Hardy-Weinberg: from q² to genotype frequencies",
    "courses": ["AP Biology"],
    "unit": "Bio 7: Natural Selection",
    "ced_topics": ["7.4", "7.5"],
    "concept": "For a gene with two alleles, p + q = 1 and, if the population is not evolving, genotype frequencies are p² + 2pq + q² = 1; since only the homozygous recessive genotype can be read from phenotype, start from q², take its square root to get q, then p = 1 − q",
    "description": "In a population 16% show the recessive phenotype. A unit square is split p by q along each side: the aa corner of area q² = 0.16 is drawn first, its side gives q = √0.16 = 0.4 and so p = 0.6; the AA block (p² = 0.36) and the two Aa blocks (pq = 0.24 each, 2pq = 0.48) fill in, and 0.36 + 0.48 + 0.16 = 1. The conditions for equilibrium are listed: no selection, no mutation, no gene flow, large population, random mating.",
    "tags": ["Hardy-Weinberg equilibrium", "p plus q equals 1", "p squared plus 2pq plus q squared", "allele frequency", "genotype frequency", "heterozygote frequency", "recessive phenotype q squared", "population genetics", "conditions for Hardy-Weinberg", "not evolving"],
    "aliases": ["how to solve a Hardy-Weinberg problem", "how to find the percentage of carriers", "what are the five Hardy-Weinberg conditions"],
    "example": "16% recessive phenotype: q² = 0.16, q = 0.4, p = 0.6, AA 0.36, Aa 0.48, aa 0.16",
}


class BioHardyWeinberg(BoardScene):
    def construct(self):
        self.title("Hardy-Weinberg equilibrium")
        L, Tp, S = -5.2, 2.0, 4.0
        p, q = 0.6, 0.4
        xm, ym = L + p * S, Tp - p * S

        def rect(x0, x1, y0, y1, col, op=0.45):
            return Rectangle(width=x1 - x0, height=y0 - y1, color=col, stroke_width=3).set_fill(col, op).move_to(
                [(x0 + x1) / 2, (y0 + y1) / 2, 0])

        outline = Square(S, color=GREY_B, stroke_width=2).move_to([L + S / 2, Tp - S / 2, 0])
        self.play(Create(outline), run_time=0.6)
        aa = rect(xm, L + S, ym, Tp - S, C3)
        aal = VGroup(T("aa", MID), T("q² = 0.16", 24)).arrange(DOWN, buff=0.05).move_to(aa)
        self.play(FadeIn(aa), Write(aal))
        self.caption("16% show the recessive trait, so q² = 0.16.", wait=0.8)

        panel = side_panel(T("q = √0.16 = 0.4", MID, C3), T("p = 1 − 0.4 = 0.6", MID, C1), center_x=3.6, width=5.4, top=2.3)
        top_q = T("q = 0.4", 24, C3).next_to(aa, UP, buff=0.0).align_to([0, Tp + 0.4, 0], DOWN)
        top_q.move_to([(xm + L + S) / 2, Tp + 0.25, 0])
        self.play(Write(panel[0]), Write(top_q))
        top_p = T("p = 0.6", 24, C1).move_to([(L + xm) / 2, Tp + 0.25, 0])
        side = VGroup(T("p", 24, C1).move_to([L - 0.3, (Tp + ym) / 2, 0]), T("q", 24, C3).move_to([L - 0.3, (ym + Tp - S) / 2, 0]))
        self.play(Write(panel[1]), Write(top_p), Write(side))
        self.caption("Take the square root for q, then p = 1 − q.", wait=0.8)

        AA = rect(L, xm, Tp, ym, C1)
        Aa1 = rect(xm, L + S, Tp, ym, C2)
        Aa2 = rect(L, xm, ym, Tp - S, C2)
        AAl = VGroup(T("AA", MID), T("p² = 0.36", 24)).arrange(DOWN, buff=0.05).move_to(AA)
        A1 = VGroup(T("Aa", MID), T("0.24", 24)).arrange(DOWN, buff=0.05).move_to(Aa1)
        A2 = VGroup(T("Aa", MID), T("0.24", 24)).arrange(DOWN, buff=0.05).move_to(Aa2)
        self.play(FadeIn(AA), Write(AAl))
        self.play(FadeIn(Aa1), FadeIn(Aa2), Write(A1), Write(A2))
        eq = side_panel(T("p² + 2pq + q² = 1", MID, HI), T("0.36 + 0.48 + 0.16 = 1", MID, HI),
                        center_x=3.6, width=5.4, top=0.6, buff=0.25)
        self.play(Write(eq[0]))
        self.play(Write(eq[1]), Indicate(VGroup(Aa1, Aa2), color=C2))
        self.caption("Carriers (Aa) are 2pq = 0.48 of the population.", wait=1.2)
        cond = T("no selection, mutation, gene flow;", SMALL, GREY_A)
        cond2 = T("large population, random mating", SMALL, GREY_A)
        cg = VGroup(cond, cond2).arrange(DOWN, aligned_edge=LEFT, buff=0.1).move_to([3.6, -1.7, 0])
        self.play(Write(cg))
        self.caption("These only hold if the population isn't evolving.", wait=1.4)
        self.ending("Did you start from q², the recessive phenotype?")
