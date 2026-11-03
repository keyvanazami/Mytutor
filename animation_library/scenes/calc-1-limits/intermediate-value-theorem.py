import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "intermediate-value-theorem",
    "title": "The intermediate value theorem",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 1: Limits and continuity",
    "ced_topics": ["1.16"],
    "concept": "the intermediate value theorem: a continuous function on [a, b] takes every value between f(a) and f(b)",
    "description": "A continuous curve from f(1) = −1 to f(4) = 3; a horizontal line at y = 1 must cross it somewhere between, shown by the crossing point. A broken graph shows why continuity is needed.",
    "tags": ["intermediate value theorem", "IVT", "continuous", "existence", "root", "zero", "closed interval"],
    "aliases": ["show there is a solution", "must cross zero", "existence theorem"],
    "example": "f(1) = −1, f(4) = 3, value 1",
}


class IntermediateValueTheorem(BoardScene):
    def construct(self):
        self.title("Intermediate value theorem")
        ax, nums = board_axes((0, 5, 1), (-2, 4, 1), x_len=7, y_len=4.6)
        VGroup(ax, nums).shift(LEFT * 2 + DOWN * 0.3)
        f = lambda x: -1 + 4 * ((x - 1) / 3) ** 2 + 0.6 * np.sin(2 * (x - 1)) * (x - 1) * (4 - x) / 3
        curve = ax.plot(f, x_range=[1, 4], color=C1, stroke_width=4)
        a = Dot(ax.c2p(1, f(1)), color=C1)
        b = Dot(ax.c2p(4, f(4)), color=C1)
        self.play(Create(ax), FadeIn(nums), run_time=1)
        self.play(FadeIn(a), FadeIn(b))
        info = side_panel(T("f(1) = −1", MID), T("f(4) = 3", MID), T("Needs: continuous\non [a, b]", MID, HI))
        self.play(Write(info[0]), Write(info[1]))
        self.caption("Start below the line y = 1, end above it.")
        line = DashedLine(ax.c2p(0, 1), ax.c2p(5, 1), color=C3)
        self.play(Create(line))
        self.caption("Draw any unbroken path between the dots…", wait=0.3)
        self.play(Create(curve), run_time=2.5)
        xs = [x for x in np.linspace(1, 4, 3001) if abs(f(x) - 1) < 0.004]
        cross = Dot(ax.c2p(xs[0], 1), color=HI, radius=0.11)
        self.play(FadeIn(cross, scale=2))
        self.caption("…it has to cross y = 1 somewhere in between.")
        self.play(Write(info[2]))
        self.caption("A jump could skip the value, so continuity matters.", color=HI, wait=2.5)
        self.ending("Is your function continuous, and what are f(a) and f(b)?")
