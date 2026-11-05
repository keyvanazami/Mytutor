import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-limiting-reactant",
    "title": "Limiting reactant with particle pictures",
    "courses": ["AP Chemistry"],
    "unit": "Chem 4: Chemical Reactions",
    "ced_topics": ["4.5"],
    "concept": "Reactants combine in the mole ratio of the balanced equation; the reactant that runs out first (the one that would make less product) is limiting and sets the amount of product, while the other is left in excess",
    "description": "For 2 H₂ + O₂ → 2 H₂O, a box holds 5 H₂ and 2 O₂; twice, two H₂ and one O₂ move across and become two H₂O, after which the O₂ is gone and one H₂ is circled as excess; a panel compares 2 O₂ → 4 H₂O with 5 H₂ → 5 H₂O to show O₂ is limiting.",
    "tags": ["limiting reactant", "limiting reagent", "excess reactant", "stoichiometry", "mole ratio", "theoretical yield", "particle diagram", "balanced equation", "which reactant runs out", "amount of product"],
    "aliases": ["how do I find the limiting reactant", "which reactant is in excess", "how much product can form"],
    "example": "2 H₂ + O₂ → 2 H₂O with 5 H₂ and 2 O₂ → 4 H₂O, 1 H₂ left over",
}


def h2():
    return VGroup(Circle(0.17, color=GREY_B, stroke_width=2).set_fill(GREY_B, 0.9),
                  Circle(0.17, color=GREY_B, stroke_width=2).set_fill(GREY_B, 0.9).shift(RIGHT * 0.3))


def o2():
    return VGroup(Circle(0.25, color=RED_C, stroke_width=2).set_fill(RED_C, 0.9),
                  Circle(0.25, color=RED_C, stroke_width=2).set_fill(RED_C, 0.9).shift(RIGHT * 0.42))


def h2o():
    o = Circle(0.25, color=RED_C, stroke_width=2).set_fill(RED_C, 0.9)
    return VGroup(o, Circle(0.17, color=GREY_B, stroke_width=2).set_fill(GREY_B, 0.9).move_to([-0.27, -0.24, 0]),
                  Circle(0.17, color=GREY_B, stroke_width=2).set_fill(GREY_B, 0.9).move_to([0.27, -0.24, 0]))


class ChemLimitingReactant(BoardScene):
    def construct(self):
        self.title("Limiting reactant")
        eq = T("2 H₂  +  O₂  →  2 H₂O", MID, HI).move_to([0, 2.5, 0])
        lb = RoundedRectangle(width=4.6, height=3.2, corner_radius=0.2, color=GREY_B, stroke_width=3).move_to([-3.6, 0.3, 0])
        rb = RoundedRectangle(width=4.6, height=3.2, corner_radius=0.2, color=GREY_B, stroke_width=3).move_to([3.6, 0.3, 0])
        arr = Arrow([-1.1, 0.3, 0], [1.1, 0.3, 0], buff=0, color=CHALK, stroke_width=6)
        self.play(Write(eq), Create(lb), Create(rb), GrowArrow(arr), run_time=1)
        hp = [(-5.1, 1.3), (-3.5, 1.4), (-2.3, 0.9), (-4.9, -0.6), (-2.5, 0.0)]
        op = [(-4.0, 0.2), (-3.2, -0.9)]
        H = VGroup(*[h2().move_to([x, y, 0]) for x, y in hp])
        O = VGroup(*[o2().move_to([x, y, 0]) for x, y in op])
        ll = T("5 H₂   2 O₂", MID, CHALK).next_to(lb, DOWN, buff=0.2)
        self.play(LaggedStart(*[FadeIn(m, scale=0.5) for m in [*H, *O]], lag_ratio=0.1), FadeIn(ll), run_time=1.2)
        self.caption("Mix 5 H₂ with 2 O₂.", wait=0.6)
        self.caption("Each O₂ uses 2 H₂ and makes 2 H₂O.", wait=0.4)
        prod_pos = [(2.3, 1.2), (3.5, 1.2), (4.7, 1.2), (2.9, -0.4), (4.1, -0.4)]
        P = VGroup()
        for k in range(2):
            grp = VGroup(H[2 * k], H[2 * k + 1], O[k])
            tgt = [h2o().move_to([*prod_pos[2 * k], 0]), h2o().move_to([*prod_pos[2 * k + 1], 0])]
            self.play(grp.animate.arrange(RIGHT, buff=0.15).move_to([0, -1.0 + 0 * k, 0]), run_time=0.7)
            self.play(ReplacementTransform(grp, VGroup(*tgt)), run_time=0.8)
            P.add(*tgt)
        rl = T("4 H₂O", MID, C2).next_to(rb, DOWN, buff=0.2)
        self.play(FadeIn(rl))
        self.caption("After two rounds, no O₂ is left.", wait=0.6)
        ring = Circle(radius=0.45, color=C3, stroke_width=5).move_to(H[4])
        ex = T("excess H₂", 26, C3).next_to(ring, DOWN, buff=0.1)
        self.play(Create(ring), FadeIn(ex))
        self.caption("O₂ is limiting; H₂ is in excess.", wait=1.0)
        cmp = VGroup(T("O₂: 2 × 2 = 4 H₂O", 30, C2), T("H₂: 5 × 1 = 5 H₂O", 30, GREY_A)).arrange(RIGHT, buff=0.9)
        cmp.move_to([0, -2.25, 0])
        self.play(FadeOut(ll), FadeOut(rl), FadeIn(cmp, shift=UP * 0.2))
        self.play(Indicate(cmp[0], color=HI))
        self.caption("The reactant that makes less product is limiting.", wait=1.5)
        self.ending("Which reactant makes less product in your problem?")
