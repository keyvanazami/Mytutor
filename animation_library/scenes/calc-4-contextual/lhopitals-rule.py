import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "lhopitals-rule",
    "title": "L'Hôpital's rule",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 4: Contextual applications of differentiation",
    "ced_topics": ["4.7"],
    "concept": "L'Hôpital's rule for 0/0 or ∞/∞ limits: the limit of f/g equals the limit of f′/g′, because near the point both act like their tangent lines",
    "description": "sin x and x both pass through 0; zoomed in they look like their tangent lines, so their ratio approaches the ratio of slopes cos 0 / 1 = 1. Checks the 0/0 form first.",
    "tags": ["L'Hopital's rule", "L'Hospital", "indeterminate form", "0/0", "infinity over infinity", "limit", "ratio of derivatives"],
    "aliases": ["lhopital", "zero over zero limit", "indeterminate limit"],
    "example": "sin x / x as x → 0",
}


class LhopitalsRule(BoardScene):
    def construct(self):
        self.title("L'Hôpital's rule")
        ax, nums = board_axes((-2, 2, 1), (-2, 2, 1), x_len=5.8, y_len=4.8, size=20)
        VGroup(ax, nums).shift(LEFT * 3.3 + DOWN * 0.3)
        s = ax.plot(np.sin, x_range=[-2, 2], color=C1, stroke_width=4)
        l = ax.plot(lambda x: x, x_range=[-2, 2], color=C2, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(s), Create(l), run_time=1.5)
        info = side_panel(
            T("lim  sin x / x  as x → 0", MID),
            T("plug in: 0/0  (indeterminate)", MID, C3),
            T("near 0 both look like lines", MID),
            T("ratio → slope ratio = cos 0 / 1 = 1", MID, HI),
            T("lim f/g = lim f′/g′", BIG, HI),
            center_x=3.5,
        )
        self.play(Write(info[0]))
        self.play(Write(info[1]))
        self.caption("First check the form: only 0/0 or ∞/∞ qualify.")
        zoom = Circle(radius=0.5, color=HI).move_to(ax.c2p(0, 0))
        self.play(Create(zoom), Write(info[2]))
        self.caption("Up close, sin x and x are nearly the same line.", wait=1.5)
        self.play(Write(info[3]))
        self.play(Write(info[4]))
        self.caption("Differentiate top and bottom separately (not the quotient rule).", color=HI, wait=2.5)
        self.ending("Is your limit really 0/0 or ∞/∞?")
