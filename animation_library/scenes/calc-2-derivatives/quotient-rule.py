import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "quotient-rule",
    "title": "The quotient rule",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 2: Differentiation, definition and basic rules",
    "ced_topics": ["2.9"],
    "concept": "the quotient rule (f/g)′ = (f′g − fg′)/g², and checking the order with the low d-high minus high d-low rhyme",
    "description": "Builds the quotient rule from the product rule on f · (1/g), then shows the 'low d-high minus high d-low, over low squared' pattern on (x² + 1)/x.",
    "tags": ["quotient rule", "derivative", "division", "fraction", "rational function", "differentiation rules"],
    "aliases": ["derivative of a fraction", "low d high minus high d low", "derivative of a quotient"],
    "example": "(x² + 1)/x",
}


class QuotientRule(BoardScene):
    def construct(self):
        self.title("The quotient rule")
        rule = VGroup(T("( f / g )′  =", BIG), frac("f′·g − f·g′", "g²", BIG, HI)).arrange(RIGHT, buff=0.3).shift(UP * 1.3)
        self.play(Write(rule), run_time=1.5)
        self.caption("Top: derivative of top times bottom, MINUS top times derivative of bottom.", wait=2)
        rhyme = T("“low d-high minus high d-low, over low squared”", MID, C2).next_to(rule, DOWN, buff=0.5)
        self.play(FadeIn(rhyme))
        self.caption("Order matters because of the minus sign.", wait=1.5)
        self.play(FadeOut(rhyme))
        ex = VGroup(
            T("f = x² + 1,  f′ = 2x      g = x,  g′ = 1", MID),
            VGroup(T("( (x² + 1)/x )′ =", MID), frac("2x · x − (x² + 1) · 1", "x²", MID, HI)).arrange(RIGHT, buff=0.25),
            VGroup(T("=", MID), frac("x² − 1", "x²", MID, HI)).arrange(RIGHT, buff=0.25),
        ).arrange(DOWN, buff=0.4).next_to(rule, DOWN, buff=0.5)
        for e in ex:
            self.play(Write(e), run_time=1.2)
            self.wait(1)
        self.caption("Name f, g, f′ and g′ first, then fill the pattern in.", color=HI, wait=2.5)
        self.ending("What are the top and bottom in your fraction?")
