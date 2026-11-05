import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-moles-molar-mass",
    "title": "Moles and molar mass: grams to moles to particles",
    "courses": ["AP Chemistry"],
    "unit": "Chem 1: Atomic Structure and Properties",
    "ced_topics": ["1.1"],
    "concept": "Molar mass (the sum of the atomic masses, in g/mol) converts grams to moles, and Avogadro's number converts moles to particles; moles are the hub of every conversion",
    "description": "A water molecule is built from H, O, H and its molar mass is added up (2 × 1.01 + 16.00 = 18.02 g/mol); then 36.0 g of water moves along a grams → moles → particles chain: ÷ 18.02 g/mol gives 2.00 mol, × 6.022×10²³ gives 1.20×10²⁴ molecules.",
    "tags": ["mole", "molar mass", "grams to moles", "avogadro's number", "6.022 x 10^23", "number of molecules", "mole conversion", "dimensional analysis", "g/mol", "particles"],
    "aliases": ["how do I convert grams to moles", "how many molecules are in a sample", "how to find molar mass"],
    "example": "36.0 g H₂O, molar mass 18.02 g/mol → 2.00 mol → 1.20×10²⁴ molecules",
}


class ChemMolesMolarMass(BoardScene):
    def construct(self):
        self.title("Moles and molar mass")
        o = atom("O", RED_C, 0.45, size=30).move_to([-4.9, 1.75, 0])
        h1 = atom("H", GREY_B, 0.3, size=24).move_to(o.get_center() + np.array([-0.62, -0.48, 0]))
        h2 = atom("H", GREY_B, 0.3, size=24).move_to(o.get_center() + np.array([0.62, -0.48, 0]))
        mol = VGroup(h1, h2, o)
        self.play(FadeIn(o, scale=0.6), FadeIn(h1, shift=RIGHT * 0.3), FadeIn(h2, shift=LEFT * 0.3), run_time=1)
        sumrow = row(T("2 × 1.01", MID, GREY_B), T("+", MID), T("16.00", MID, RED_B), T("=", MID),
                     T("18.02 g/mol", MID, HI), buff=0.2).move_to([0.9, 1.65, 0])
        self.play(Write(sumrow[0]), Indicate(VGroup(h1, h2), color=HI), run_time=0.9)
        self.play(Write(sumrow[1:3]), Indicate(o, color=HI), run_time=0.8)
        self.play(Write(sumrow[3:]), run_time=0.7)
        self.caption("Molar mass: add up the atomic masses.", wait=1.0)

        grp, boxes, arrows = flow("grams", "moles", "particles", buff=3.2, colors=[C1, HI, C2], size=MID)
        grp.move_to([0, -0.45, 0])
        l1 = T("÷ 18.02 g/mol", 26, C1).next_to(arrows[0], UP, buff=0.18)
        l2 = T("× 6.022×10²³", 26, C2).next_to(arrows[1], UP, buff=0.18)
        self.play(FadeIn(boxes), run_time=0.8)
        v1 = T("36.0 g", MID, C1).next_to(boxes[0], DOWN, buff=0.4)
        self.play(FadeIn(v1, shift=UP * 0.2))
        tok = Dot(boxes[0].get_right(), radius=0.12, color=HI)
        self.play(GrowArrow(arrows[0]), FadeIn(l1), run_time=0.8)
        self.play(tok.animate.move_to(boxes[1].get_left()), run_time=0.9)
        v2 = T("2.00 mol", MID, HI).next_to(boxes[1], DOWN, buff=0.4)
        self.play(FadeIn(v2, shift=UP * 0.2), FadeOut(tok))
        self.caption("Grams ÷ molar mass = moles.", wait=1.0)
        tok2 = Dot(boxes[1].get_right(), radius=0.12, color=HI)
        self.play(GrowArrow(arrows[1]), FadeIn(l2), run_time=0.8)
        self.play(tok2.animate.move_to(boxes[2].get_left()), run_time=0.9)
        v3 = T("1.20×10²⁴", MID, C2).next_to(boxes[2], DOWN, buff=0.4)
        v3b = T("molecules", 26, C2).next_to(v3, DOWN, buff=0.12)
        self.play(FadeIn(VGroup(v3, v3b), shift=UP * 0.2), FadeOut(tok2))
        self.caption("Moles × Avogadro's number = particles.", wait=1.2)
        ring = SurroundingRectangle(boxes[1], color=HI, buff=0.15, stroke_width=5)
        self.play(Create(ring), Indicate(v2, color=HI))
        self.caption("Moles are the hub: always convert through them.", wait=1.5)
        self.ending("What is the molar mass of the substance in your problem?")
