import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "logarithms",
    "title": "Logarithms as the inverse of exponentials",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 2: Exponential and logarithmic functions",
    "ced_topics": ["P 2.9", "P 2.10", "P 2.11", "P 2.13"],
    "concept": "a logarithm answers 'what exponent?': log_b(y) = x means bˣ = y; the log graph is the exponential graph reflected over y = x",
    "description": "2ˣ = 8 is rewritten as log₂ 8 = 3 by asking what power of 2 makes 8; the graph of 2ˣ is reflected over y = x into log₂ x, swapping points like (3, 8) and (8, 3).",
    "tags": ["logarithm", "log", "inverse of exponential", "exponent", "log base b", "natural log", "ln", "log graph", "rewrite in exponential form"],
    "aliases": ["what does log mean", "convert log to exponential form", "solve for the exponent"],
    "example": "log₂ 8 = 3",
}


class Logarithms(BoardScene):
    def construct(self):
        self.title("A log asks: which exponent?")
        q = VGroup(T("2^? = 8", BIG), T("log₂ 8 = 3", BIG, HI)).arrange(DOWN, buff=0.4).to_edge(LEFT, buff=0.8).shift(UP * 1.2)
        self.play(Write(q[0]))
        self.caption("What power of 2 gives 8?", wait=1)
        self.play(TransformFromCopy(q[0], q[1]))
        self.caption("log₂ 8 is that exponent: 3.")
        rule = T("log_b(y) = x  ⇔  bˣ = y", MID, C2).next_to(q, DOWN, buff=0.5, aligned_edge=LEFT)
        self.play(Write(rule))
        ax, nums = board_axes((-1, 9, 2), (-1, 9, 2), x_len=4.8, y_len=4.8, size=18)
        VGroup(ax, nums).shift(RIGHT * 3.4 + DOWN * 0.4)
        e = ax.plot(lambda x: 2 ** x, x_range=[-1, 3.1], color=C3, stroke_width=4)
        l = ax.plot(np.log2, x_range=[0.5, 9], color=C2, stroke_width=4)
        m = DashedLine(ax.c2p(-1, -1), ax.c2p(9, 9), color=GREY_B)
        self.play(Create(ax), FadeIn(nums), Create(e), Create(m), run_time=1.5)
        p1, p2 = Dot(ax.c2p(3, 8), color=C3), Dot(ax.c2p(8, 3), color=C2)
        self.play(FadeIn(p1))
        self.play(TransformFromCopy(e, l), TransformFromCopy(p1, p2, path_arc=-1), run_time=1.5)
        self.caption("Swap x and y: 2ˣ reflects into log₂ x.", wait=1.5)
        self.caption("(3, 8) on 2ˣ becomes (8, 3) on log₂ x.", color=HI, wait=2.5)
        self.ending("Rewrite yours as 'base to what power equals…'.")
