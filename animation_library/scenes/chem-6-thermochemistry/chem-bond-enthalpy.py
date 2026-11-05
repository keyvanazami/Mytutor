import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-bond-enthalpy",
    "title": "Bond enthalpies: break bonds (in), form bonds (out)",
    "courses": ["AP Chemistry"],
    "unit": "Chem 6: Thermochemistry",
    "ced_topics": ["6.7"],
    "concept": "Breaking bonds always absorbs energy and forming bonds always releases it, so ΔH ≈ Σ(bonds broken) − Σ(bonds formed); a reaction is exothermic when the bonds formed are stronger than those broken",
    "description": "On an energy ladder, H₂ and Cl₂ climb from the reactant level as their bonds break into separate atoms (+436 + 242 = +678 kJ), then the atoms drop to the product level as two H–Cl bonds form (2 × 431 = 862 kJ released); the net arrow from reactants to products shows ΔH = 678 − 862 = −184 kJ/mol.",
    "tags": ["bond enthalpy", "bond energy", "bonds broken minus bonds formed", "breaking bonds absorbs energy", "forming bonds releases energy", "enthalpy of reaction", "exothermic", "H2 + Cl2", "energy diagram", "average bond enthalpies"],
    "aliases": ["is bond breaking endothermic or exothermic", "how to calculate delta H from bond energies", "why is the reaction exothermic"],
    "example": "H₂ + Cl₂ → 2 HCl: H–H 436, Cl–Cl 242, H–Cl 431 kJ/mol → ΔH = −184 kJ/mol",
}


def hb(r=0.2):
    return Circle(r, color=GREY_B, stroke_width=2).set_fill(GREY_B, 0.9)


def clb(r=0.3):
    return Circle(r, color=GREEN_C, stroke_width=2).set_fill(GREEN_C, 0.9)


class ChemBondEnthalpy(BoardScene):
    def construct(self):
        self.title("Bond enthalpies")
        k = 0.005
        y_r = -1.25
        y_a, y_p = y_r + 678 * k, y_r - 184 * k
        lr = Line([-6.4, y_r, 0], [-3.4, y_r, 0], color=CHALK, stroke_width=5)
        la = Line([-1.5, y_a, 0], [1.5, y_a, 0], color=CHALK, stroke_width=5)
        lp = Line([3.4, y_p, 0], [6.4, y_p, 0], color=CHALK, stroke_width=5)
        tr = T("H₂ + Cl₂", 28).next_to(lr, DOWN, buff=0.12)
        ta = T("2 H + 2 Cl", 28).next_to(la, DOWN, buff=0.12)
        tp = T("2 HCl", 28).next_to(lp, DOWN, buff=0.12)
        self.play(Create(lr), FadeIn(tr))
        H = [hb(), hb()]
        C = [clb(), clb()]
        H[0].move_to([-5.95, y_r + 0.32, 0]); H[1].move_to([-5.57, y_r + 0.32, 0])
        C[0].move_to([-4.45, y_r + 0.38, 0]); C[1].move_to([-3.89, y_r + 0.38, 0])
        self.play(*[FadeIn(m, scale=0.5) for m in H + C])
        self.caption("Start: H₂ and Cl₂ molecules.", wait=0.4)
        up = Arrow([-2.4, y_r, 0], [-2.4, y_a, 0], buff=0, color=C3, stroke_width=6)
        ul = VGroup(T("break bonds", 28, C3), T("+436 + 242", 28, C3), T("= +678 kJ", 28, C3)).arrange(DOWN, buff=0.1)
        ul.move_to([-4.85, 0.9, 0])
        self.play(Create(la), FadeIn(ta), GrowArrow(up),
                  H[0].animate.move_to([-1.2, y_a + 0.35, 0]), H[1].animate.move_to([-0.4, y_a + 0.35, 0]),
                  C[0].animate.move_to([0.4, y_a + 0.4, 0]), C[1].animate.move_to([1.2, y_a + 0.4, 0]), run_time=1.6)
        self.play(FadeIn(ul))
        self.caption("Breaking bonds absorbs energy: uphill.", wait=0.8)
        dn = Arrow([2.4, y_a, 0], [2.4, y_p, 0], buff=0, color=C2, stroke_width=6)
        dl = VGroup(T("form bonds", 28, C2), T("2 × 431", 28, C2), T("= 862 kJ out", 28, C2)).arrange(DOWN, buff=0.1)
        dl.move_to([4.9, 0.6, 0])
        self.play(Create(lp), FadeIn(tp), GrowArrow(dn),
                  H[0].animate.move_to([3.75, y_p + 0.32, 0]), C[0].animate.move_to([4.2, y_p + 0.38, 0]),
                  H[1].animate.move_to([5.25, y_p + 0.32, 0]), C[1].animate.move_to([5.7, y_p + 0.38, 0]), run_time=1.6)
        self.play(FadeIn(dl))
        self.caption("Forming bonds releases energy: downhill.", wait=0.8)
        net = DashedLine([-3.4, y_r, 0], [3.4, y_r, 0], color=HI, stroke_width=3)
        nd = Arrow([0, y_r, 0], [0, y_p, 0], buff=0, color=HI, stroke_width=6)
        nl = T("ΔH = 678 − 862 = −184 kJ/mol", MID, HI).move_to([-1.0, -2.45, 0])
        self.play(Create(net), GrowArrow(nd), Write(nl), run_time=1.3)
        self.caption("Formed more than broken: net exothermic.", wait=0.8)
        self.caption("ΔH = bonds broken − bonds formed.", wait=1.4)
        self.ending("Which bonds break and which form in your reaction?")
