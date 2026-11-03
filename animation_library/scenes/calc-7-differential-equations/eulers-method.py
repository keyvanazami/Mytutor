import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "eulers-method",
    "title": "Euler's method",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 7: Differential equations",
    "ced_topics": ["7.5"],
    "concept": "Euler's method: approximate a solution by taking small steps along the tangent line, new y = old y + slope × step size",
    "description": "For dy/dx = y with y(0) = 1, steps of size 0.5 follow the slope at each point (y + 0.5·y); the zigzag path is compared with the true curve eˣ, showing the underestimate and how smaller steps help.",
    "tags": ["Euler's method", "numerical approximation", "step size", "differential equation", "tangent line steps", "approximate solution"],
    "aliases": ["approximate y using Euler's method with steps", "Euler step table"],
    "example": "dy/dx = y, y(0) = 1, step 0.5",
}


class EulersMethod(BoardScene):
    def construct(self):
        self.title("Euler's method")
        ax, nums = board_axes((0, 2, 0.5), (0, 8, 2), x_len=5.6, y_len=4.8, size=18)
        VGroup(ax, nums).shift(LEFT * 3.4 + DOWN * 0.3)
        true = ax.plot(np.exp, x_range=[0, 2], color=C1, stroke_width=3)
        self.play(Create(ax), FadeIn(nums), Create(true), run_time=1.5)
        rows = [T("x      y      slope", SMALL, GREY_A)]
        x, y, h = 0.0, 1.0, 0.5
        pts = [(x, y)]
        for _ in range(4):
            rows.append(T(f"{x:.1f}    {y:.3f}    {y:.3f}", SMALL))
            y = y + h * y
            x += h
            pts.append((x, y))
        rows.append(T(f"{x:.1f}    {y:.3f}", SMALL, HI))
        table = side_panel(T("new y = y + slope × 0.5", MID, HI), *rows, center_x=3.6, buff=0.22)
        self.play(Write(table[0]), FadeIn(table[1]))
        self.caption("Start at (0, 1). The slope there is dy/dx = y = 1.")
        d0 = Dot(ax.c2p(*pts[0]), color=HI)
        self.play(FadeIn(d0))
        for i in range(4):
            seg = Line(ax.c2p(*pts[i]), ax.c2p(*pts[i + 1]), color=C3, stroke_width=4)
            self.play(Create(seg), FadeIn(Dot(ax.c2p(*pts[i + 1]), color=HI)), FadeIn(table[i + 2]), run_time=1)
            if i == 0:
                self.caption("Walk along that slope for one step, then re-measure.", wait=1)
        self.play(FadeIn(table[6]))
        self.caption("Euler: 5.06 vs true e² ≈ 7.39: underestimates here.")
        self.caption("Smaller steps follow the curve more closely.", color=HI, wait=2.5)
        self.ending("What is your step size and starting slope?")
