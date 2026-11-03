import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "squeeze-theorem",
    "title": "The squeeze theorem",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 1: Limits and continuity",
    "ced_topics": ["1.8"],
    "concept": "the squeeze (sandwich) theorem: a function trapped between two functions with the same limit has that limit too",
    "description": "x² sin(1/x) wiggles between y = x² and y = −x²; both outer curves go to 0 at x = 0, so the trapped function is squeezed to 0.",
    "tags": ["squeeze theorem", "sandwich theorem", "bounded", "oscillating", "limit", "sin(1/x)", "inequalities"],
    "aliases": ["pinching theorem", "trapped between two functions"],
    "example": "x² sin(1/x) between ±x²",
}


class SqueezeTheorem(BoardScene):
    def construct(self):
        self.title("The squeeze theorem")
        ax, nums = board_axes((-1, 1, 0.5), (-1, 1, 0.5), x_len=8, y_len=4.6, size=20)
        VGroup(ax, nums).shift(DOWN * 0.3)
        up = ax.plot(lambda x: x * x, x_range=[-1, 1], color=C2, stroke_width=3)
        lo = ax.plot(lambda x: -x * x, x_range=[-1, 1], color=C2, stroke_width=3)
        g = ax.plot(lambda x: x * x * np.sin(1 / x) if abs(x) > 1e-4 else 0, x_range=[-1, 1, 0.0015], color=HI, stroke_width=3)
        self.play(Create(ax), FadeIn(nums), run_time=1)
        self.play(Create(up), Create(lo))
        self.caption("Two outer curves: y = x² and y = −x².", wait=1.5)
        self.play(Create(g), run_time=3)
        self.caption("A wiggly function stays trapped between them.", wait=1.5)
        self.play(ax.animate.scale(1.0), Indicate(Dot(ax.c2p(0, 0), color=C3), scale_factor=3), run_time=1.5)
        self.caption("Both outer curves → 0 at x = 0, so the middle one must too.")
        box = T("lower ≤ f ≤ upper,  same limit  ⇒  f has it too", MID, HI)
        box.add_background_rectangle(color=BOARD, opacity=0.9).move_to(UP * 2.3)
        self.play(FadeIn(box))
        self.wait(2)
        self.ending("Can you trap your function between two simpler ones?")
