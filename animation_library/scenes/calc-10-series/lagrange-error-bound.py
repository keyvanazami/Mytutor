import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "lagrange-error-bound",
    "title": "Lagrange error bound",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 10: Infinite sequences and series",
    "ced_topics": ["10.12"],
    "concept": "the Lagrange error bound: the error of a degree-n Taylor polynomial is at most max|f⁽ⁿ⁺¹⁾| · |x − a|ⁿ⁺¹ / (n + 1)!",
    "description": "The cubic Taylor polynomial of eˣ at 0 is compared with eˣ at x = 1.5; the gap (about 0.29) is bounded by M · 1.5⁴ / 4! with M = e^1.5 < 4.5, giving error < 0.95.",
    "tags": ["Lagrange error bound", "Taylor remainder", "error bound", "remainder estimate", "maximum of the next derivative", "Taylor polynomial", "approximation error"],
    "aliases": ["how accurate is the Taylor approximation", "remainder term", "error at most"],
    "example": "eˣ, degree 3 at 0, x = 1.5",
}


class LagrangeErrorBound(BoardScene):
    def construct(self):
        self.title("Lagrange error bound")
        ax, nums = board_axes((-1, 2, 0.5), (0, 6, 1), x_len=5.6, y_len=4.6, size=18)
        VGroup(ax, nums).shift(LEFT * 3.4 + DOWN * 0.3)
        P3 = lambda x: 1 + x + x * x / 2 + x ** 3 / 6
        e = ax.plot(np.exp, x_range=[-1, 1.75], color=C1, stroke_width=4)
        p = ax.plot(P3, x_range=[-1, 1.75], color=C3, stroke_width=3)
        self.play(Create(ax), FadeIn(nums), Create(e), Create(p), run_time=1.5)
        self.caption("eˣ and its degree-3 Taylor polynomial at 0.")
        gap = Line(ax.c2p(1.5, P3(1.5)), ax.c2p(1.5, np.exp(1.5)), color=HI, stroke_width=6)
        self.play(Create(gap))
        self.caption("The gap at x = 1.5 is the error (about 0.29).", wait=1)
        panel = side_panel(
            T("error ≤ M · |x − a|ⁿ⁺¹ / (n + 1)!", MID, HI),
            T("M = max of |f⁽ⁿ⁺¹⁾| between a and x", SMALL),
            T("n = 3, x = 1.5:  M = e^1.5 < 4.5", MID),
            T("error < 4.5 · 1.5⁴ / 4! ≈ 0.95", MID, C2),
            center_x=3.6,
        )
        for q in panel:
            self.play(Write(q))
            self.wait(0.8)
        self.caption("Use the NEXT derivative, bounded on the interval.", color=HI, wait=2.5)
        self.ending("What bounds the next derivative on your interval?")
