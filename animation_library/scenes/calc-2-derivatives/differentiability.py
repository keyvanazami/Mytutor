import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "differentiability",
    "title": "When a function is not differentiable",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 2: Differentiation, definition and basic rules",
    "ced_topics": ["2.4"],
    "concept": "differentiability: corners, cusps, vertical tangents and discontinuities have no derivative; differentiable implies continuous",
    "description": "Zooming into a smooth curve makes it look like a line; zooming into the corner of y = |x| never does, because the left and right slopes (−1 and 1) disagree.",
    "tags": ["differentiable", "differentiability", "corner", "cusp", "absolute value", "vertical tangent", "continuity", "local linearity"],
    "aliases": ["where is f not differentiable", "differentiable implies continuous", "sharp corner no derivative"],
    "example": "y = |x| at 0 and a smooth curve",
}


class Differentiability(BoardScene):
    def construct(self):
        self.title("Smooth vs. corner")
        ax1 = Axes(x_range=[-2, 2, 1], y_range=[-0.5, 2.5, 1], x_length=5, y_length=2.6,
                   axis_config={"color": GREY_B, "include_tip": False}).shift(LEFT * 3.3 + DOWN * 1.3)
        ax2 = ax1.copy().shift(RIGHT * 6.6)
        smooth = ax1.plot(lambda x: 0.5 * x * x + 0.3, x_range=[-2, 2], color=C1, stroke_width=4)
        corner = ax2.plot(lambda x: abs(x) + 0.3, x_range=[-2, 2], color=C2, stroke_width=4)
        self.play(Create(ax1), Create(ax2), Create(smooth), Create(corner), run_time=2)
        l1 = T("smooth", MID, C1).next_to(ax1, DOWN, buff=0.15)
        l2 = T("y = |x|", MID, C2).next_to(ax2, DOWN, buff=0.15)
        self.play(FadeIn(l1), FadeIn(l2))
        self.caption("Zoom in close to x = 0 on each.", wait=1)
        c1 = ax1.c2p(0, 0.3)
        c2 = ax2.c2p(0, 0.3)
        z1 = Circle(radius=0.6, color=HI).move_to(c1)
        z2 = Circle(radius=0.6, color=HI).move_to(c2)
        self.play(Create(z1), Create(z2))
        # what you see inside the magnifier
        mag1 = VGroup(Line(LEFT * 1.4, RIGHT * 1.4, color=C1, stroke_width=5)).move_to(UP * 1.5 + LEFT * 3.3)
        mag2 = VGroup(Line(LEFT * 1.2 + UP * 1.2, ORIGIN, color=C2, stroke_width=5),
                      Line(ORIGIN, RIGHT * 1.2 + UP * 1.2, color=C2, stroke_width=5)).move_to(UP * 1.5 + RIGHT * 3.3)
        f1 = SurroundingRectangle(mag1, color=HI, buff=0.35)
        f2 = SurroundingRectangle(mag2, color=HI, buff=0.35)
        self.play(TransformFromCopy(z1, f1), TransformFromCopy(z2, f2), run_time=1)
        self.play(Create(mag1), Create(mag2), run_time=1)
        self.caption("Smooth: looks like one line, so one slope.")
        s1 = T("slope −1", SMALL, C3).next_to(f2, LEFT, buff=0.2)
        s2 = T("slope +1", SMALL, C3).next_to(f2, RIGHT, buff=0.2)
        self.play(Write(s1), Write(s2))
        self.caption("Corner: still a corner. Left slope −1, right slope +1.")
        self.caption("Slopes disagree, so no derivative at a corner or cusp.", color=HI, wait=2.5)
        self.ending("Does your graph have a corner, cusp or break?")
