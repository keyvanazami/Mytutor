import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "ratio-test",
    "title": "The ratio test",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 10: Infinite sequences and series",
    "ced_topics": ["10.8"],
    "concept": "the ratio test: L = lim |aₙ₊₁/aₙ|; L < 1 converges absolutely (the series acts geometric), L > 1 diverges, L = 1 inconclusive",
    "description": "For Σ n/2ⁿ the ratio of consecutive terms is computed for growing n and approaches 1/2, so eventually each term is about half the one before, like a convergent geometric series.",
    "tags": ["ratio test", "series", "absolute convergence", "factorial", "exponential terms", "limit of ratio", "inconclusive", "converges", "diverges"],
    "aliases": ["a n plus 1 over a n", "series with factorials", "ratio test limit"],
    "example": "Σ n / 2ⁿ",
}


class RatioTest(BoardScene):
    def construct(self):
        self.title("Ratio test")
        a = lambda n: n / 2 ** n
        rows = VGroup(T("n      aₙ₊₁ / aₙ", MID, GREY_A))
        for n in (1, 2, 5, 10, 50):
            rows.add(T(f"{n:<4}   {a(n + 1) / a(n):.4f}", MID))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.25).to_edge(LEFT, buff=1).shift(DOWN * 0.2)
        self.play(Write(rows[0]))
        self.caption("Σ n/2ⁿ: compare each term with the one before.", wait=0.5)
        for r in rows[1:]:
            self.play(FadeIn(r, shift=RIGHT * 0.2), run_time=0.6)
        self.caption("The ratios settle on 1/2.")
        panel = side_panel(T("L = lim |aₙ₊₁ / aₙ| = 1/2", MID, HI), T("L < 1: converges (absolutely)", MID, C2),
                           T("L > 1: diverges", MID, C3), T("L = 1: no conclusion", MID), center_x=3.4)
        for p in panel:
            self.play(Write(p))
            self.wait(0.6)
        self.caption("Eventually each term ≈ half the last: like a geometric series.", color=HI, wait=2.5)
        self.ending("Write aₙ₊₁ / aₙ for yours and simplify.")
