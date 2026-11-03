import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "geometric-series",
    "title": "Geometric series",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 10: Infinite sequences and series",
    "ced_topics": ["10.1", "10.2"],
    "concept": "geometric series a + ar + ar² + … converge to a/(1 − r) when |r| < 1 and diverge otherwise; partial sums",
    "description": "A square is filled by halves: 1/2 + 1/4 + 1/8 + … with partial sums approaching 1, then the formula a/(1 − r) and the |r| < 1 condition with a diverging example.",
    "tags": ["geometric series", "common ratio", "converge", "diverge", "sum of infinite series", "partial sums", "a over 1 minus r"],
    "aliases": ["sum of a geometric series", "infinite geometric sum", "does the series converge"],
    "example": "1/2 + 1/4 + 1/8 + … = 1",
}


class GeometricSeries(BoardScene):
    def construct(self):
        self.title("Geometric series")
        sq = Square(4.4, color=GREY_B).shift(LEFT * 3.4 + DOWN * 0.3)
        self.play(Create(sq))
        x0, y0 = sq.get_corner(DL)[:2]
        w, h = 4.4, 4.4
        x, y = x0, y0
        total = 0
        cols = [C1, C2, C3, C4, HI, C1, C2, C3]
        read = None
        for i in range(8):
            if i % 2 == 0:
                piece = Rectangle(width=w / 2, height=h).move_to([x + w / 4, y + h / 2, 0]); x += w / 2; w /= 2
            else:
                piece = Rectangle(width=w, height=h / 2).move_to([x + w / 2, y + h / 4, 0]); y += h / 2; h /= 2
            piece.set_fill(cols[i], 0.6).set_stroke(BOARD, 2)
            total += 0.5 ** (i + 1)
            new = side_panel(T(f"S{i + 1} = {total:.4f}", BIG, HI), top=2.0, center_x=3.6)
            anims = [FadeIn(piece)] + ([Write(new)] if read is None else [ReplacementTransform(read, new)])
            self.play(*anims, run_time=0.7 if i > 2 else 1)
            read = new
            if i == 0:
                self.caption("Shade half the square, then half of what is left, and so on.", wait=0.5)
        self.caption("Partial sums 1/2 + 1/4 + 1/8 + … close in on 1.")
        panel = side_panel(T("a + ar + ar² + …  =  a / (1 − r)", MID, C2), T("only if |r| < 1", MID, C3),
                           T("1/2 ÷ (1 − 1/2) = 1 ✓", MID), T("1 + 2 + 4 + …  (r = 2) diverges", SMALL), top=0.8, center_x=3.6)
        for p in panel:
            self.play(Write(p))
            self.wait(0.6)
        self.caption("Find the first term a and the ratio r first.", color=HI, wait=2.5)
        self.ending("What are a and r in your series?")
