import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-rate-law-from-data",
    "title": "Finding a rate law from initial-rate data",
    "courses": ["AP Chemistry"],
    "unit": "Chem 5: Kinetics",
    "ced_topics": ["5.2"],
    "concept": "Compare two experiments where only one reactant's concentration changes: if the concentration is multiplied by a factor and the rate by that factor to the n, the reaction is order n in that reactant; then any row gives k",
    "description": "A three-experiment table for A + B → products is highlighted two rows at a time: from experiment 1 to 2, [A] doubles and the rate goes ×4, so 2ⁿ = 4 and n = 2; from 1 to 3, [B] doubles and the rate is unchanged, so 2ᵐ = 1 and m = 0; the rate law rate = k[A]² is written and k = 2.0×10⁻³ ÷ (0.10)² = 0.20 M⁻¹s⁻¹.",
    "tags": ["rate law", "initial rates method", "reaction order", "rate constant", "method of initial rates", "second order", "zero order", "units of k", "kinetics data table", "rate = k[A]^m[B]^n"],
    "aliases": ["how do I find the order of a reaction from a table", "how to find the rate constant k", "what are the units of k"],
    "example": "[A] 0.10→0.20 gives rate ×4 (order 2); [B] 0.10→0.20 gives rate ×1 (order 0); k = 0.20 M⁻¹s⁻¹",
}


class ChemRateLawFromData(BoardScene):
    def construct(self):
        self.title("Rate law from data")
        rows = [["exp", "[A] (M)", "[B] (M)", "rate (M/s)"], ["1", "0.10", "0.10", "2.0×10⁻³"],
                ["2", "0.20", "0.10", "8.0×10⁻³"], ["3", "0.10", "0.20", "2.0×10⁻³"]]
        tab, cells = grid_table(rows, size=30, row_height=0.72)
        tab.move_to([-2.6, 1.2, 0])
        self.play(FadeIn(tab), run_time=1)
        self.caption("A + B → products: compare two rows at a time.", wait=0.8)

        def rows_box(i, j):
            return VGroup(*[SurroundingRectangle(VGroup(*cells[k]), color=HI, buff=0.08, stroke_width=3) for k in (i, j)])

        b12 = rows_box(1, 2)
        self.play(Create(b12))
        a1 = CurvedArrow(cells[1][1].get_left() + LEFT * 0.1, cells[2][1].get_left() + LEFT * 0.1, angle=PI / 2, color=C1)
        r1 = CurvedArrow(cells[1][3].get_right() + RIGHT * 0.1, cells[2][3].get_right() + RIGHT * 0.1, angle=-PI / 2, color=C3)
        self.play(Create(a1), Create(r1), cells[2][1].animate.set_color(C1), cells[2][3].animate.set_color(C3))
        t1 = VGroup(row(T("[A] × 2", MID, C1), T("→", MID), T("rate × 4", MID, C3)),
                    T("2ⁿ = 4,  so n = 2", MID, HI)).arrange(DOWN, buff=0.22, aligned_edge=LEFT).move_to([4.2, 1.85, 0])
        self.play(Write(t1[0]))
        self.play(Write(t1[1]))
        self.caption("Exp 1 → 2: [A] doubles, rate quadruples.", wait=1.0)

        b13 = rows_box(1, 3)
        self.play(ReplacementTransform(b12, b13), FadeOut(a1), FadeOut(r1),
                  cells[2][1].animate.set_color(CHALK), cells[2][3].animate.set_color(CHALK))
        a2 = CurvedArrow(cells[1][2].get_right() + RIGHT * 0.05, cells[3][2].get_right() + RIGHT * 0.05, angle=-PI / 2, color=C2)
        self.play(Create(a2), cells[3][2].animate.set_color(C2), Indicate(cells[3][3], color=C3))
        t2 = VGroup(row(T("[B] × 2", MID, C2), T("→", MID), T("rate × 1", MID, C3)),
                    T("2ᵐ = 1,  so m = 0", MID, HI)).arrange(DOWN, buff=0.22, aligned_edge=LEFT).move_to([4.2, 0.2, 0])
        self.play(Write(t2[0]))
        self.play(Write(t2[1]))
        self.caption("Exp 1 → 3: [B] doubles, rate stays the same.", wait=1.0)
        law = T("rate = k[A]²", BIG, HI).move_to([-2.6, -1.35, 0])
        kk = T("k = 2.0×10⁻³ ÷ (0.10)² = 0.20 M⁻¹s⁻¹", MID, CHALK).move_to([0, -2.25, 0])
        self.play(Write(law))
        self.caption("B does not appear: it is zero order.", wait=0.8)
        self.play(Write(kk), run_time=1.2)
        self.caption("Plug any row in to find k.", wait=1.5)
        self.ending("Which two rows in your table change only one reactant?")
