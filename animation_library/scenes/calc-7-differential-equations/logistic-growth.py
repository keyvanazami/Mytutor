import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "logistic-growth",
    "title": "Logistic growth",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 7: Differential equations",
    "ced_topics": ["7.9"],
    "concept": "logistic growth dP/dt = kP(1 − P/L): growth slows as the population nears the carrying capacity L, and grows fastest at P = L/2",
    "description": "A population curve starts like exponential growth, bends at L/2 where dP/dt is largest, and levels off at the carrying capacity L = 100; a curve starting above L decreases to it.",
    "tags": ["logistic", "logistic growth", "carrying capacity", "limiting value", "population", "differential equation", "fastest growth", "inflection"],
    "aliases": ["dP/dt = kP(1 − P/L)", "population growing fastest", "limit of the population"],
    "example": "L = 100, k = 1, P(0) = 5",
}


class LogisticGrowth(BoardScene):
    def construct(self):
        self.title("Logistic growth")
        ax, nums = board_axes((0, 10, 2), (0, 140, 50), x_len=7, y_len=4.6, size=18, x_label="t", y_label="P")
        VGroup(ax, nums).shift(LEFT * 2.6 + DOWN * 0.3)
        L, k = 100, 1.0
        P = lambda t, p0: L / (1 + (L / p0 - 1) * np.exp(-k * t))
        cap = DashedLine(ax.c2p(0, L), ax.c2p(10, L), color=C3)
        half = DashedLine(ax.c2p(0, 50), ax.c2p(10, 50), color=GREY_B, stroke_width=2)
        self.play(Create(ax), FadeIn(nums), run_time=1)
        eq = side_panel(T("dP/dt = kP(1 − P/L)", MID, HI), T("L = carrying capacity", MID, C3), T("fastest at P = L/2", MID, C2), center_x=4.3, width=4.6)
        self.play(Write(eq[0]))
        g = ax.plot(lambda t: P(t, 5), x_range=[0, 10], color=C1, stroke_width=4)
        self.caption("Small P: almost exponential growth.", wait=0.2)
        self.play(Create(g), run_time=3)
        self.play(Create(cap), Write(eq[1]))
        self.caption("Near L, the (1 − P/L) factor shrinks to 0: growth stops.")
        tstar = np.log(L / 5 - 1) / k
        self.play(Create(half), FadeIn(Dot(ax.c2p(tstar, 50), color=C2, radius=0.1)), Write(eq[2]))
        self.caption("Steepest where P = L/2 (the inflection point).")
        g2 = ax.plot(lambda t: P(t, 135), x_range=[0, 10], color=C4, stroke_width=3)
        self.play(Create(g2), run_time=1.5)
        self.caption("Start above L and it falls back to L. Either way, P → L.", color=HI, wait=2.5)
        self.ending("What is the carrying capacity in yours?")
