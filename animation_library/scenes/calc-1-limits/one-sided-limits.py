import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "one-sided-limits",
    "title": "Left-hand and right-hand limits",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 1: Limits and continuity",
    "ced_topics": ["1.5", "1.6"],
    "concept": "one-sided limits; the two-sided limit exists only when the left and right limits agree",
    "description": "A piecewise graph with a jump at x = 1. A dot approaches from the left (height 1) and from the right (height 3); since they disagree, the two-sided limit does not exist.",
    "tags": ["one-sided limit", "left-hand limit", "right-hand limit", "jump discontinuity", "piecewise", "limit does not exist", "DNE"],
    "aliases": ["limit from the left", "limit from the right", "when does a limit not exist"],
    "example": "piecewise jump at x = 1 from 1 to 3",
}


class OneSidedLimits(BoardScene):
    def construct(self):
        self.title("Left and right limits")
        ax, nums = board_axes((-1, 3, 1), (-1, 4, 1), x_len=6.5, y_len=4.6)
        VGroup(ax, nums).shift(LEFT * 2.6 + DOWN * 0.3)
        left = ax.plot(lambda x: 0.5 * x + 0.5, x_range=[-0.8, 1], color=C1, stroke_width=4)
        right = ax.plot(lambda x: 3 + 0.3 * (x - 1), x_range=[1, 2.8], color=C2, stroke_width=4)
        o1 = Circle(radius=0.09, color=C1, stroke_width=4).set_fill(BOARD, 1).move_to(ax.c2p(1, 1))
        o2 = Dot(ax.c2p(1, 3), color=C2, radius=0.09)
        self.play(Create(ax), FadeIn(nums), run_time=1)
        self.play(Create(left), Create(right), FadeIn(o1), FadeIn(o2), run_time=1.5)
        self.caption("The graph jumps at x = 1.")

        xl = ValueTracker(-0.6)
        dl = always_redraw(lambda: Dot(ax.c2p(xl.get_value(), 0.5 * xl.get_value() + 0.5), color=HI))
        self.add(dl)
        self.caption("From the left, heights head to 1.", wait=0.2)
        self.play(xl.animate.set_value(0.98), run_time=2.5)
        panel = side_panel(T("left limit = 1", MID, HI), T("right limit = 3", MID, C3),
                           T("1 ≠ 3, so the two-sided\nlimit does not exist", MID), center_x=3.6)
        l1, l2, verdict = panel
        self.play(Write(l1))
        xr = ValueTracker(2.6)
        dr = always_redraw(lambda: Dot(ax.c2p(xr.get_value(), 3 + 0.3 * (xr.get_value() - 1)), color=C3))
        self.add(dr)
        self.caption("From the right, heights head to 3.", wait=0.2)
        self.play(xr.animate.set_value(1.02), run_time=2.5)
        self.play(Write(l2))
        self.play(Write(verdict))
        self.caption("A limit exists only when both sides agree.", color=HI, wait=2.5)
        self.ending("Check both sides on your graph.")
