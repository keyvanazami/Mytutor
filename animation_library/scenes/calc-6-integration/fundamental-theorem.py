import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "fundamental-theorem",
    "title": "The fundamental theorem of calculus",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 6: Integration and accumulation of change",
    "ced_topics": ["6.4", "6.7"],
    "concept": "the fundamental theorem of calculus: the area under f from a to b equals F(b) − F(a) for any antiderivative F, and d/dx ∫ₐˣ f(t) dt = f(x)",
    "description": "Thin slices of area under f(x) = x on [1, 3] are each f · dx = the small rise of F(x) = x²/2; stacking the rises gives F(3) − F(1) = 4, matching the shaded area. Part 1 is shown as the area growing at rate f(x).",
    "tags": ["fundamental theorem of calculus", "FTC", "antiderivative", "F(b) − F(a)", "evaluate definite integral", "derivative of an integral", "net change theorem"],
    "aliases": ["FTC part 1", "FTC part 2", "evaluate the integral with an antiderivative"],
    "example": "∫₁³ x dx = 9/2 − 1/2 = 4",
}


class FundamentalTheorem(BoardScene):
    def construct(self):
        self.title("Fundamental theorem of calculus")
        ax, nums = board_axes((0, 4, 1), (0, 4, 1), x_len=5.6, y_len=4.4, size=20)
        VGroup(ax, nums).shift(LEFT * 3.4 + DOWN * 0.4)
        g = ax.plot(lambda x: x, x_range=[0, 3.8], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)
        area = ax.get_area(g, x_range=[1, 3], color=C2, opacity=0.5)
        self.play(FadeIn(area))
        panel = side_panel(
            T("area from 1 to 3 = 4", MID, C2),
            T("F(x) = x²/2  (F′ = f)", MID),
            T("F(3) − F(1) = 9/2 − 1/2 = 4", MID, HI),
            T("∫ₐᵇ f(x) dx = F(b) − F(a)", BIG, HI),
            T("d/dx ∫ₐˣ f(t) dt = f(x)", MID, C3),
            center_x=3.4,
        )
        self.play(Write(panel[0]))
        self.caption("Slice the area: each thin slice is f(x) · dx…", wait=0.3)
        slices = ax.get_riemann_rectangles(g, x_range=[1, 3], dx=0.25, input_sample_type="center",
                                           color=HI, fill_opacity=0.5, stroke_width=1, stroke_color=BOARD)
        self.play(ReplacementTransform(area, slices))
        self.caption("…which is how much F rises over that slice.")
        self.play(Write(panel[1]))
        self.play(Write(panel[2]))
        self.caption("All the little rises add up to F(b) − F(a).")
        self.play(Write(panel[3]))
        self.wait(1)
        self.play(Write(panel[4]))
        self.caption("And the area grows at rate f(x): part 1.", color=HI, wait=2.5)
        self.ending("What is an antiderivative of your integrand?")
