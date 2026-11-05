import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-hess-law",
    "title": "Hess's law: two paths, same ΔH",
    "courses": ["AP Chemistry"],
    "unit": "Chem 6: Thermochemistry",
    "ced_topics": ["6.9"],
    "concept": "Enthalpy is a state function, so ΔH depends only on the start and end; reversing a reaction flips the sign of ΔH, multiplying it scales ΔH, and adding reactions adds their ΔH values",
    "description": "An energy-level diagram has C + O₂ at the top, CO + ½O₂ in the middle and CO₂ at the bottom: one arrow goes straight down (−393.5 kJ), another from CO to CO₂ (−283.0 kJ), and the unknown arrow from C to CO is found as −393.5 − (−283.0) = −110.5 kJ; beside it the second equation is reversed (sign flips to +283.0) and the equations are added.",
    "tags": ["hess's law", "enthalpy is a state function", "reverse reaction flip sign", "add equations", "enthalpy of reaction", "energy level diagram", "combustion of carbon", "carbon monoxide", "manipulating equations", "target equation"],
    "aliases": ["how do I use hess's law", "what happens to delta H when you reverse a reaction", "how to combine equations to get the target"],
    "example": "C + O₂ → CO₂ (−393.5); CO + ½O₂ → CO₂ (−283.0) ⇒ C + ½O₂ → CO (−110.5 kJ)",
}


class ChemHessLaw(BoardScene):
    def construct(self):
        self.title("Hess's law")
        k = 0.011
        yt = 1.9
        ym, yb = yt - 110.5 * k, yt - 393.5 * k
        top = Line([-4.6, yt, 0], [-1.2, yt, 0], color=CHALK, stroke_width=5)
        mid = Line([-2.9, ym, 0], [0.4, ym, 0], color=CHALK, stroke_width=5)
        bot = Line([-4.6, yb, 0], [0.4, yb, 0], color=CHALK, stroke_width=5)
        lt = T("C + O₂", 28).next_to(top, UP, buff=0.1)
        lm = T("CO + ½O₂", 28).next_to(mid, UP, buff=0.1).shift(RIGHT * 0.6)
        lb = T("CO₂", 28).next_to(bot, LEFT, buff=0.15)
        self.play(Create(top), FadeIn(lt), Create(bot), FadeIn(lb), run_time=0.9)
        a1 = Arrow([-4.0, yt, 0], [-4.0, yb, 0], buff=0, color=C1, stroke_width=6)
        l1 = T("−393.5", 28, C1).next_to(a1, RIGHT, buff=0.1).shift(DOWN * 0.6)
        self.play(GrowArrow(a1), FadeIn(l1))
        self.caption("Path 1: carbon burns straight to CO₂.", wait=0.6)
        self.play(Create(mid), FadeIn(lm))
        a2 = Arrow([-0.3, ym, 0], [-0.3, yb, 0], buff=0, color=C2, stroke_width=6)
        l2 = T("−283.0", 28, C2).next_to(a2, LEFT, buff=0.1)
        self.play(GrowArrow(a2), FadeIn(l2))
        self.caption("Path 2 goes through CO first.", wait=0.4)
        a3 = Arrow([-1.7, yt, 0], [-1.7, ym, 0], buff=0, color=HI, stroke_width=6)
        l3 = T("?", BIG, HI).next_to(a3, LEFT, buff=0.12)
        self.play(GrowArrow(a3), FadeIn(l3))
        self.caption("Same start, same end: same total ΔH.", wait=0.6)
        self.play(Indicate(VGroup(a3, a2), color=HI), Indicate(a1, color=HI), run_time=1.2)
        panel = side_panel(T("C + O₂ → CO₂", MID, C1), T("ΔH = −393.5", MID, C1),
                           T("CO₂ → CO + ½O₂", MID, C2), T("ΔH = +283.0  (flipped)", MID, C2),
                           T("C + ½O₂ → CO", MID, HI), T("ΔH = −110.5 kJ", BIG, HI),
                           center_x=3.85, width=5.6, top=2.6, buff=0.2)
        line = Line([1.4, 0, 0], [6.3, 0, 0], color=GREY_A, stroke_width=2).next_to(panel[3], DOWN, buff=0.12)
        line.set_x(3.85)
        self.play(Write(panel[0:2]), run_time=0.9)
        self.play(Write(panel[2:4]), run_time=0.9)
        self.caption("Reverse the CO equation: the sign of ΔH flips.", wait=0.6)
        self.play(Create(line), Write(panel[4:]), run_time=1.0)
        l3n = T("−110.5", 28, HI).next_to(a3, LEFT, buff=0.12)
        self.play(ReplacementTransform(l3, l3n))
        self.caption("Add them: −393.5 + 283.0 = −110.5 kJ.", wait=1.4)
        self.ending("Which given equations must you flip or scale?")
