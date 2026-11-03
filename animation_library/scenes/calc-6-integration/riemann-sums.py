import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "riemann-sums",
    "title": "Riemann sums: left, right and midpoint",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 6: Integration and accumulation of change",
    "ced_topics": ["6.2", "6.3"],
    "concept": "Riemann sums approximate the area under a curve with rectangles (left, right, midpoint); more, thinner rectangles get closer to the definite integral",
    "description": "Under y = x²/4 + 1 on [0, 4], left, right and midpoint rectangles are drawn with their totals, then n grows from 4 to 64 and the sum closes in on the exact area 9.33.",
    "tags": ["Riemann sum", "left Riemann sum", "right Riemann sum", "midpoint sum", "rectangles", "area under a curve", "approximation", "overestimate", "underestimate", "sigma notation"],
    "aliases": ["approximate area with rectangles", "LRAM RRAM MRAM", "left endpoint approximation"],
    "example": "y = x²/4 + 1 on [0, 4]",
}


class RiemannSums(BoardScene):
    def construct(self):
        self.title("Riemann sums")
        ax, nums = board_axes((0, 4.5, 1), (0, 5, 1), x_len=6.6, y_len=4.6)
        VGroup(ax, nums).shift(LEFT * 3 + DOWN * 0.3)
        f = lambda x: x * x / 4 + 1
        g = ax.plot(f, x_range=[0, 4.3], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)

        def rsum(n, kind):
            dx = 4 / n
            pts = {"left": [i * dx for i in range(n)], "right": [(i + 1) * dx for i in range(n)],
                   "center": [(i + 0.5) * dx for i in range(n)]}[kind]
            return sum(f(p) * dx for p in pts)

        rects = None
        total = None
        for kind, word, col in (("left", "left", C2), ("right", "right", C3), ("center", "midpoint", HI)):
            new = ax.get_riemann_rectangles(g, x_range=[0, 4], dx=1, input_sample_type=kind,
                                            color=col, fill_opacity=0.45, stroke_width=1, stroke_color=BOARD)
            lab = side_panel(T(f"{word}, n = 4", MID, col), T(f"sum = {rsum(4, kind):.2f}", MID, col))
            if rects is None:
                self.play(Create(new), Write(lab), run_time=1.2)
            else:
                self.play(ReplacementTransform(rects, new), ReplacementTransform(total, lab), run_time=1.2)
            rects, total = new, lab
            self.caption({"left": "Left: heights from left edges (under, since f rises).",
                          "right": "Right: heights from right edges (over).",
                          "center": "Midpoint: heights from the middles."}[kind], wait=1.5)
        for n in (8, 16, 64):
            new = ax.get_riemann_rectangles(g, x_range=[0, 4], dx=4 / n, input_sample_type="center",
                                            color=HI, fill_opacity=0.45, stroke_width=0.5 if n < 64 else 0, stroke_color=BOARD)
            lab = side_panel(T(f"midpoint, n = {n}", MID, HI), T(f"sum = {rsum(n, 'center'):.3f}", MID, HI))
            self.play(ReplacementTransform(rects, new), ReplacementTransform(total, lab), run_time=1)
            rects, total = new, lab
            self.wait(0.6)
        exact = side_panel(T("exact area = 9.333…", MID, C2), top=0.6)
        self.play(Write(exact))
        self.caption("More, thinner rectangles → the exact area (the integral).", color=HI, wait=2.5)
        self.ending("Which points set your rectangle heights?")
