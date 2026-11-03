import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "partial-fractions",
    "title": "Partial fractions",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 6: Integration and accumulation of change",
    "ced_topics": ["6.12"],
    "concept": "partial fraction decomposition: split a rational function with distinct linear factors into simple fractions A/(x − a) + B/(x − b), each integrating to a logarithm",
    "description": "1/((x − 1)(x + 2)) is split into A/(x − 1) + B/(x + 2); covering up each factor finds A = 1/3, B = −1/3, and each piece integrates to (1/3) ln|x − 1| − (1/3) ln|x + 2| + C.",
    "tags": ["partial fractions", "decomposition", "rational function", "integration techniques", "natural log", "linear factors", "cover-up method"],
    "aliases": ["split the fraction", "integrate a rational function", "A over x minus a"],
    "example": "∫ 1/((x − 1)(x + 2)) dx",
}


class PartialFractions(BoardScene):
    def construct(self):
        self.title("Partial fractions")
        a = VGroup(frac("1", "(x − 1)(x + 2)", BIG), T("=", BIG), frac("A", "x − 1", BIG, C2), T("+", BIG), frac("B", "x + 2", BIG, C3)).arrange(RIGHT, buff=0.3).shift(UP * 1.5)
        self.play(Write(a), run_time=1.5)
        self.caption("Split one hard fraction into two easy ones.")
        b = T("1 = A(x + 2) + B(x − 1)", MID).next_to(a, DOWN, buff=0.6)
        self.play(Write(b))
        self.caption("Multiply through by the denominator.", wait=1)
        c = VGroup(T("x = 1:   1 = 3A  →  A = 1/3", MID, C2), T("x = −2:  1 = −3B  →  B = −1/3", MID, C3)).arrange(DOWN, aligned_edge=LEFT, buff=0.25).next_to(b, DOWN, buff=0.4)
        self.play(Write(c[0]))
        self.play(Write(c[1]))
        self.caption("Pick x values that make one term vanish.")
        d = T("∫ = (1/3) ln|x − 1| − (1/3) ln|x + 2| + C", MID, HI).next_to(c, DOWN, buff=0.5)
        self.play(Write(d))
        self.caption("Each simple fraction integrates to a natural log.", color=HI, wait=2.5)
        self.ending("Can you factor your denominator into linear pieces?")
