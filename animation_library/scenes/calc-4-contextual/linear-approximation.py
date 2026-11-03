import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "linear-approximation",
    "title": "Local linearity and linear approximation",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 4: Contextual applications of differentiation",
    "ced_topics": ["4.6"],
    "concept": "linear approximation (local linearization): near a point, the tangent line L(x) = f(a) + f′(a)(x − a) is a good estimate of f(x)",
    "description": "Zooming in on y = √x at x = 4 the curve becomes nearly the tangent line; the tangent L(x) = 2 + (x − 4)/4 estimates √4.2 ≈ 2.05, close to the true 2.0494.",
    "tags": ["linear approximation", "linearization", "tangent line approximation", "local linearity", "estimate", "tangent line", "over or under estimate"],
    "aliases": ["use the tangent line to approximate", "L(x)", "estimate a square root"],
    "example": "√x at 4, estimating √4.2",
}


class LinearApproximation(BoardScene):
    def construct(self):
        self.title("Tangent line ≈ curve, up close")
        ax, nums = board_axes((0, 8, 1), (0, 3, 1), x_len=6.6, y_len=3.6, size=20)
        VGroup(ax, nums).shift(LEFT * 3.2 + UP * 0.2)
        f = np.sqrt
        L = lambda x: 2 + (x - 4) / 4
        g = ax.plot(f, x_range=[0.05, 8], color=C1, stroke_width=4)
        tl = ax.plot(L, x_range=[0.5, 8], color=C3, stroke_width=3)
        dot = Dot(ax.c2p(4, 2), color=HI)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)
        self.play(Create(tl), FadeIn(dot))
        lab = T("L(x) = 2 + (x − 4)/4", MID, C3).next_to(ax, DOWN, buff=0.3)
        self.play(Write(lab))
        self.caption("The tangent line at x = 4 hugs the curve near the point.", wait=1.5)
        box = Square(0.5, color=HI).move_to(ax.c2p(4, 2))
        zx = Axes(x_range=[3.8, 4.4, 0.2], y_range=[1.95, 2.1, 0.05], x_length=4.6, y_length=3.4,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(RIGHT * 3.7 + UP * 0.4)
        frame = SurroundingRectangle(zx, color=HI, buff=0.1)
        zg = zx.plot(f, x_range=[3.8, 4.4], color=C1, stroke_width=4)
        zt = zx.plot(L, x_range=[3.8, 4.4], color=C3, stroke_width=3)
        self.play(Create(box))
        self.play(TransformFromCopy(box, frame), Create(zx), run_time=1)
        self.play(Create(zg), Create(zt), run_time=1.5)
        self.caption("Zoomed in, curve and line are almost the same.", wait=1.5)
        p = Dot(zx.c2p(4.2, L(4.2)), color=HI)
        res = VGroup(T("√4.2 ≈ L(4.2) = 2.05", MID, HI), T("true: 2.0494…", SMALL)).arrange(DOWN, aligned_edge=LEFT)
        res.next_to(frame, DOWN, buff=0.2)
        self.play(FadeIn(p), Write(res))
        self.caption("Curve bends down here, so the tangent slightly overestimates.", wait=2)
        self.ending("What is the nearest easy point to yours?")
