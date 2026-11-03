import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "alternating-series",
    "title": "Alternating series test and error bound",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 10: Infinite sequences and series",
    "ced_topics": ["10.7", "10.9", "10.12"],
    "concept": "alternating series test: if the terms shrink in size and go to 0, the alternating series converges; the error after n terms is at most the next term; absolute vs conditional convergence",
    "description": "Partial sums of 1 − 1/2 + 1/3 − 1/4 + … hop back and forth on a number line with shrinking steps, closing in on ln 2 ≈ 0.693; the gap to the limit is always smaller than the next step.",
    "tags": ["alternating series", "alternating series test", "error bound", "alternating series remainder", "conditional convergence", "absolute convergence", "partial sums"],
    "aliases": ["alternating harmonic series", "error less than the next term", "conditionally convergent"],
    "example": "1 − 1/2 + 1/3 − 1/4 + … = ln 2",
}


class AlternatingSeries(BoardScene):
    def construct(self):
        self.title("Alternating series")
        line = NumberLine(x_range=[0, 1.05, 0.1], length=11, color=GREY_B, include_numbers=False).shift(DOWN * 1.5)
        labels = VGroup(*[T(f"{v:.1f}", SMALL, GREY_A).next_to(line.n2p(v), DOWN, buff=0.15) for v in np.arange(0, 1.01, 0.2)])
        self.play(Create(line), FadeIn(labels))
        s = 0.0
        read = None
        for n in range(1, 11):
            term = (-1) ** (n + 1) / n
            y = 2.0 - 0.3 * n
            arr = Arrow(line.n2p(s) + UP * (y + 1.5), line.n2p(s + term) + UP * (y + 1.5), buff=0,
                        color=C3 if term > 0 else C1, stroke_width=4, max_tip_length_to_length_ratio=0.12)
            drop = DashedLine(line.n2p(s + term) + UP * (y + 1.5), line.n2p(s + term), color=GREY_B, stroke_width=1)
            s += term
            new = T(f"S{n} = {s:.4f}", MID, HI).to_corner(UR, buff=0.5).shift(DOWN * 0.6)
            anims = [GrowArrow(arr), Create(drop)] + ([Write(new)] if read is None else [ReplacementTransform(read, new)])
            self.play(*anims, run_time=0.9 if n < 4 else 0.45)
            read = new
            if n == 3:
                self.caption("Forward 1, back 1/2, forward 1/3: the steps shrink to 0.", wait=0.3)
        target = Line(line.n2p(np.log(2)) + DOWN * 0.1, line.n2p(np.log(2)) + UP * 0.4, color=C2, stroke_width=6)
        tl = T("ln 2 ≈ 0.693", SMALL, C2).next_to(line.n2p(np.log(2)), DOWN, buff=0.55)
        self.play(Create(target), Write(tl))
        self.caption("The sums zigzag around the limit, trapping it: it converges.")
        err = T("error after n terms ≤ next term", MID, C2).next_to(read, DOWN, buff=0.3).align_to(read, RIGHT)
        self.play(Write(err))
        self.caption("Here |S10 − ln 2| < 1/11.", wait=1.5)
        self.caption("Σ 1/n diverges, so this one converges only conditionally.", color=HI, wait=2.5)
        self.ending("Do your terms shrink to 0 in size?")
