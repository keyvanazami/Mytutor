import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "log-properties",
    "title": "Properties of logarithms",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 2: Exponential and logarithmic functions",
    "ced_topics": ["P 2.12", "P 2.13"],
    "concept": "log rules come from exponent rules: log(ab) = log a + log b, log(a/b) = log a − log b, log(aⁿ) = n log a; solving exponential equations by taking logs",
    "description": "Multiplying powers of 2 adds exponents (8 · 4 = 2³ · 2² = 2⁵), which is the product rule log₂(8·4) = 3 + 2; then the quotient and power rules, and 3ˣ = 20 solved with x = ln 20 / ln 3.",
    "tags": ["log properties", "logarithm rules", "product rule", "quotient rule", "power rule", "expand logarithms", "condense logarithms", "solve exponential equations", "change of base"],
    "aliases": ["log of a product", "bring the exponent down", "take the log of both sides"],
    "example": "log₂(8·4) = 5, 3ˣ = 20",
}


class LogProperties(BoardScene):
    def construct(self):
        self.title("Log rules are exponent rules")
        a = T("8 · 4 = 2³ · 2² = 2³⁺² = 2⁵ = 32", MID).shift(UP * 1.9)
        b = T("log₂(8 · 4) = log₂ 8 + log₂ 4 = 3 + 2", MID, HI).next_to(a, DOWN, buff=0.4)
        self.play(Write(a))
        self.caption("Multiplying powers adds their exponents…", wait=1)
        self.play(Write(b))
        self.caption("…and logs ARE exponents, so log of a product is a sum.")
        rules = VGroup(
            T("log(ab) = log a + log b", MID, C2),
            T("log(a/b) = log a − log b", MID, C3),
            T("log(aⁿ) = n · log a", MID, C4),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).next_to(b, DOWN, buff=0.5)
        for r in rules:
            self.play(Write(r), run_time=0.9)
        self.caption("Dividing subtracts; a power comes down in front.")
        self.play(FadeOut(a), FadeOut(b), rules.animate.move_to(UP * 1.9))
        solve = VGroup(T("3ˣ = 20", MID), T("ln 3ˣ = ln 20", MID), T("x · ln 3 = ln 20", MID, C4),
                       T("x = ln 20 / ln 3 ≈ 2.73", MID, HI)).arrange(DOWN, aligned_edge=LEFT, buff=0.25).next_to(rules, DOWN, buff=0.5)
        for s in solve:
            self.play(Write(s), run_time=0.8)
            self.wait(0.4)
        self.caption("Unknown in the exponent? Take logs; the power rule frees it.", color=HI, wait=2.5)
        self.ending("Which rule fits the next step of yours?")
