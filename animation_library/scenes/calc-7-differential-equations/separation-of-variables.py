import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "separation-of-variables",
    "title": "Separation of variables and exponential models",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 7: Differential equations",
    "ced_topics": ["7.6", "7.7", "7.8"],
    "concept": "solving separable differential equations: move all y terms to one side and x terms to the other, integrate both sides, use the initial condition; dy/dt = ky gives exponential growth y = y₀eᵏᵗ",
    "description": "dy/dt = 0.5y is separated to dy/y = 0.5 dt, integrated to ln|y| = 0.5t + C, solved with y(0) = 2 to get y = 2e^(0.5t); the curve is drawn growing faster as y grows.",
    "tags": ["separation of variables", "separable differential equation", "exponential growth", "exponential decay", "dy/dt = ky", "initial condition", "particular solution", "general solution"],
    "aliases": ["separate the variables", "solve the differential equation", "rate proportional to amount"],
    "example": "dy/dt = 0.5y, y(0) = 2",
}


class SeparationOfVariables(BoardScene):
    def construct(self):
        self.title("Separation of variables")
        steps = VGroup(
            T("dy/dt = 0.5 y,   y(0) = 2", MID),
            T("dy / y = 0.5 dt", MID, C2),
            T("ln|y| = 0.5 t + C", MID, C3),
            T("y = A e^(0.5 t),   A = 2", MID),
            T("y = 2 e^(0.5 t)", BIG, HI),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.35).to_edge(LEFT, buff=0.6).shift(DOWN * 0.2)
        notes = ["", "All y's with dy, all t's with dt.", "Integrate both sides (one + C is enough).",
                 "Solve for y; use y(0) = 2 to find the constant.", "The particular solution."]
        self.play(Write(steps[0]))
        self.caption("The rate depends on how much there is.", wait=1)
        for s, n in zip(steps[1:], notes[1:]):
            self.play(Write(s))
            self.caption(n, wait=1.2)
        ax, nums = board_axes((0, 4, 1), (0, 15, 5), x_len=4.6, y_len=4, size=18, x_label="t")
        VGroup(ax, nums).shift(RIGHT * 3.6 + DOWN * 0.3)
        g = ax.plot(lambda t: 2 * np.exp(0.5 * t), x_range=[0, 4], color=HI, stroke_width=4)
        self.play(Create(ax), FadeIn(nums))
        self.play(Create(g), run_time=2)
        self.caption("dy/dt = ky always gives exponential growth (k > 0) or decay (k < 0).", color=HI, wait=2.5)
        self.ending("Can you get all the y's on one side in yours?")
