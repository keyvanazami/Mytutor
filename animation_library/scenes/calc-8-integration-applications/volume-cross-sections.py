import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "volume-cross-sections",
    "title": "Volumes with known cross sections",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 8: Applications of integration",
    "ced_topics": ["8.7", "8.8"],
    "concept": "volume by cross sections: the base region sets the side length of each slice, the cross-section shape gives its area A(x), and the volume is ∫ A(x) dx",
    "description": "Over the base under y = 1 − x²/4, square cross sections stand on vertical segments of the base; each square's side is the segment length s(x), its area s², and they stack into a solid.",
    "tags": ["cross sections", "known cross sections", "volume", "square cross sections", "semicircle cross sections", "triangle cross sections", "base region", "A(x)"],
    "aliases": ["solid whose cross sections are squares", "volume with semicircle cross sections"],
    "example": "base between y = 1 − x²/4 and y = 0 on [−2, 2], square slices",
}


class VolumeCrossSections(BoardScene):
    def construct(self):
        self.title("Known cross sections")
        ax = Axes(x_range=[-2.5, 2.5, 1], y_range=[-0.5, 1.5, 1], x_length=6.5, y_length=2.6,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(LEFT * 2.8 + DOWN * 1.6)
        top = lambda x: 1 - x * x / 4
        g = ax.plot(top, x_range=[-2, 2], color=C1, stroke_width=4)
        base = ax.get_area(g, x_range=[-2, 2], color=C1, opacity=0.25)
        self.play(Create(ax), Create(g), FadeIn(base), run_time=1.5)
        self.caption("The base: the region under y = 1 − x²/4.")
        x = 1.0
        s_len = ax.c2p(0, top(x))[1] - ax.c2p(0, 0)[1]
        seg = Line(ax.c2p(x, 0), ax.c2p(x, top(x)), color=C3, stroke_width=6)
        self.play(Create(seg))
        self.caption("At each x, the slice across the base has length s = 1 − x²/4.")
        sq = Square(s_len, color=C3, fill_opacity=0.5).next_to(seg, UP, buff=0).shift(RIGHT * 0.0)
        sq.apply_matrix([[1, 0.45, 0], [0, 1, 0], [0, 0, 1]])
        sq.next_to(seg.get_top(), UP, buff=0).align_to(seg, LEFT)
        self.play(DrawBorderThenFill(sq))
        self.caption("Stand a square on it (leaning back in 3-D): area s².")
        many = VGroup()
        for t in np.linspace(-1.8, 1.8, 13):
            sl = ax.c2p(0, top(t))[1] - ax.c2p(0, 0)[1]
            q = Square(sl, color=C2, fill_opacity=0.2, stroke_width=1.5).apply_matrix([[1, 0.45, 0], [0, 1, 0], [0, 0, 1]])
            q.move_to(ax.c2p(t, top(t))).align_to(ax.c2p(t, top(t)), DOWN).align_to(ax.c2p(t, 0), LEFT)
            many.add(q)
        self.play(LaggedStart(*[FadeIn(q) for q in many], lag_ratio=0.1), run_time=2)
        panel = side_panel(T("V = ∫ A(x) dx", BIG, HI), T("square: A = s²", MID), T("semicircle: A = (π/8)s²", MID),
                           T("equilateral △: A = (√3/4)s²", MID), center_x=4.4, top=2.4, width=4.4)
        self.play(Write(panel))
        self.caption("Stack the slices: integrate the area formula of the shape.", color=HI, wait=2.5)
        self.ending("What is the side length s in your base?")
