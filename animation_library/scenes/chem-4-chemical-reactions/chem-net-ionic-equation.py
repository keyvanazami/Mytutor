import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-net-ionic-equation",
    "title": "Net ionic equations and spectator ions",
    "courses": ["AP Chemistry"],
    "unit": "Chem 4: Chemical Reactions",
    "ced_topics": ["4.2", "4.3"],
    "concept": "Soluble ionic compounds exist as separate ions in water; ions that appear unchanged on both sides are spectators, and the net ionic equation keeps only the species that actually change",
    "description": "A beaker of AgNO₃ and NaCl solution shows Ag⁺, NO₃⁻, Na⁺ and Cl⁻ ions; Ag⁺ and Cl⁻ pair up and sink as solid AgCl while Na⁺ and NO₃⁻ keep drifting; beside it the molecular equation is written, split into a complete ionic equation, the spectators Na⁺ and NO₃⁻ are crossed out on both sides, leaving Ag⁺(aq) + Cl⁻(aq) → AgCl(s).",
    "tags": ["net ionic equation", "spectator ions", "complete ionic equation", "precipitation reaction", "solubility rules", "aqueous ions", "AgCl precipitate", "double replacement", "particle diagram", "dissociation"],
    "aliases": ["how do I write a net ionic equation", "what are spectator ions", "which ions cancel out"],
    "example": "AgNO₃(aq) + NaCl(aq) → AgCl(s) + NaNO₃(aq); net: Ag⁺ + Cl⁻ → AgCl(s)",
}


def ion(label, color, r=0.42):
    c = Circle(radius=r, color=color, stroke_width=3).set_fill(color, 0.35)
    return VGroup(c, T(label, 24, CHALK).move_to(c))


class ChemNetIonicEquation(BoardScene):
    def construct(self):
        self.title("Net ionic equations")
        bk = VGroup(Line([-6.4, 1.6, 0], [-6.4, -2.5, 0]), Line([-6.4, -2.5, 0], [-2.0, -2.5, 0]),
                    Line([-2.0, -2.5, 0], [-2.0, 1.6, 0])).set_color(GREY_A).set_stroke(width=4)
        water = Rectangle(width=4.4, height=3.6, stroke_width=0, fill_color=BLUE_E, fill_opacity=0.35).move_to([-4.2, -0.7, 0])
        self.play(Create(bk), FadeIn(water), run_time=0.8)
        ag = [ion("Ag⁺", GREY_B).move_to(p) for p in ([-5.6, 0.6, 0], [-3.3, -0.6, 0])]
        cl = [ion("Cl⁻", GREEN_C).move_to(p) for p in ([-4.3, 0.2, 0], [-5.4, -1.2, 0])]
        na = [ion("Na⁺", PURPLE_B).move_to(p) for p in ([-2.8, 0.7, 0], [-4.3, -1.5, 0])]
        no = [ion("NO₃⁻", BLUE_C, 0.48).move_to(p) for p in ([-4.6, 1.1, 0], [-2.9, -1.7, 0])]
        self.play(LaggedStart(*[FadeIn(m, scale=0.5) for m in ag + no + na + cl], lag_ratio=0.08), run_time=1.3)
        eq1 = T("AgNO₃(aq) + NaCl(aq) → AgCl(s) + NaNO₃(aq)", 26, CHALK)
        fit_width(eq1, 8.2)
        eq1.move_to([2.45, 2.3, 0])
        self.play(Write(eq1), run_time=1.2)
        self.caption("Mix AgNO₃ and NaCl: all four ions float apart.", wait=0.6)

        left = [T(s, 30, c) for s, c in (("Ag⁺", GREY_B), ("+", CHALK), ("NO₃⁻", BLUE_C), ("+", CHALK), ("Na⁺", PURPLE_B),
                                          ("+", CHALK), ("Cl⁻", GREEN_C))]
        right = [T(s, 30, c) for s, c in (("→ AgCl(s)", HI), ("+", CHALK), ("Na⁺", PURPLE_B), ("+", CHALK), ("NO₃⁻", BLUE_C))]
        l1 = row(*left, buff=0.18).move_to([2.55, 1.2, 0])
        l2 = row(*right, buff=0.18).move_to([2.55, 0.45, 0])
        self.play(Write(l1), Write(l2), run_time=1.4)
        self.caption("Split every soluble compound into its ions.", wait=0.6)

        solid = Rectangle(width=2.6, height=0.55, stroke_width=0, fill_color=GREY_B, fill_opacity=0.6).move_to([-4.2, -2.2, 0])
        sl = T("AgCl(s)", 26, HI).move_to(solid)
        self.play(ag[0].animate.move_to([-4.7, -2.2, 0]).scale(0.7), cl[0].animate.move_to([-4.2, -2.2, 0]).scale(0.7),
                  ag[1].animate.move_to([-3.7, -2.2, 0]).scale(0.7), cl[1].animate.move_to([-5.2, -2.2, 0]).scale(0.7),
                  na[0].animate.shift(LEFT * 0.4 + DOWN * 0.3), no[0].animate.shift(RIGHT * 0.5),
                  na[1].animate.shift(UP * 0.6 + LEFT * 0.4), no[1].animate.shift(UP * 0.9), run_time=1.6)
        self.play(FadeIn(solid), FadeOut(VGroup(*ag, *cl)), FadeIn(sl), run_time=0.6)
        self.caption("Ag⁺ and Cl⁻ form the solid; Na⁺, NO₃⁻ just watch.", wait=0.6)
        crosses = VGroup(*[Line(m.get_corner(DL), m.get_corner(UR), color=C3, stroke_width=5)
                           for m in (l1[2], l1[4], l2[2], l2[4])])
        self.play(Create(crosses), *[Indicate(m, color=C3) for m in na + no], run_time=1.2)
        self.caption("Cross out the spectator ions on both sides.", wait=0.6)
        net = T("Ag⁺(aq) + Cl⁻(aq) → AgCl(s)", BIG, HI).move_to([2.55, -0.9, 0])
        fit_width(net, 7.4)
        box_ = SurroundingRectangle(net, color=HI, buff=0.2)
        self.play(Write(net), Create(box_), run_time=1.2)
        self.caption("What is left is the net ionic equation.", wait=1.5)
        self.ending("Which ions in your reaction stay dissolved the whole time?")
