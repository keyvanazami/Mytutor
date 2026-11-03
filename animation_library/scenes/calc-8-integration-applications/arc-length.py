import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "arc-length",
    "title": "Arc length",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 8: Applications of integration",
    "ced_topics": ["8.13"],
    "concept": "arc length of a curve: tiny pieces are hypotenuses √(dx² + dy²) = √(1 + (dy/dx)²) dx; integrate them from a to b",
    "description": "The curve y = x^(3/2) is approximated by straight chords, each a tiny right triangle with legs dx and dy; the hypotenuse leads to L = ∫ √(1 + (f′(x))²) dx.",
    "tags": ["arc length", "length of a curve", "pythagorean theorem", "integral", "dy/dx", "hypotenuse", "distance along a curve"],
    "aliases": ["length of the curve from a to b", "arc length formula"],
    "example": "y = x^(3/2) on [0, 4]",
}


class ArcLength(BoardScene):
    def construct(self):
        self.title("Arc length")
        ax, nums = board_axes((0, 4.5, 1), (0, 8.5, 2), x_len=5.6, y_len=4.8, size=20)
        VGroup(ax, nums).shift(LEFT * 3.4 + DOWN * 0.3)
        f = lambda x: x ** 1.5
        g = ax.plot(f, x_range=[0, 4], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)
        chords = VGroup(*[Line(ax.c2p(a, f(a)), ax.c2p(a + 1, f(a + 1)), color=C3, stroke_width=4) for a in range(4)])
        self.play(Create(chords))
        self.caption("Approximate the curve with straight pieces.")
        a = 2
        tri = VGroup(
            Line(ax.c2p(a, f(a)), ax.c2p(a + 1, f(a)), color=C2, stroke_width=4),
            Line(ax.c2p(a + 1, f(a)), ax.c2p(a + 1, f(a + 1)), color=HI, stroke_width=4),
        )
        dxl = T("dx", SMALL, C2).next_to(tri[0], DOWN, buff=0.1)
        dyl = T("dy", SMALL, HI).next_to(tri[1], RIGHT, buff=0.1)
        self.play(Create(tri), FadeIn(dxl), FadeIn(dyl))
        self.caption("Each piece is a hypotenuse: √(dx² + dy²).")
        panel = side_panel(T("√(dx² + dy²)", MID), T("= √(1 + (dy/dx)²) dx", MID),
                           T("L = ∫ₐᵇ √(1 + f′(x)²) dx", BIG, HI), center_x=3.5)
        for p in panel:
            self.play(Write(p))
            self.wait(0.8)
        self.caption("Shrink the pieces and add them all: an integral.", color=HI, wait=2.5)
        self.ending("What is f′(x) for your curve?")
