import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "integral-test",
    "title": "The integral test and p-series",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 10: Infinite sequences and series",
    "ced_topics": ["10.4", "10.5"],
    "concept": "the integral test: a positive decreasing series behaves like the improper integral of the same function; p-series Σ 1/nᵖ converges exactly when p > 1",
    "description": "Bars of height 1/n stand over the curve y = 1/x so the series has more area than ∫₁^∞ 1/x dx, which diverges; for 1/n² the bars sit under the curve shifted by one, whose integral converges.",
    "tags": ["integral test", "p-series", "harmonic series", "improper integral", "converge", "diverge", "decreasing", "positive terms"],
    "aliases": ["does 1/n squared converge", "p series test", "compare a series with an integral"],
    "example": "Σ 1/n vs ∫ 1/x, Σ 1/n²",
}


class IntegralTest(BoardScene):
    def construct(self):
        self.title("Integral test")
        ax, nums = board_axes((0, 8, 1), (0, 1.2, 0.5), x_len=6.6, y_len=3.8, size=18)
        VGroup(ax, nums).shift(LEFT * 3 + DOWN * 0.4)
        g = ax.plot(lambda x: 1 / x, x_range=[0.85, 8], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)
        bars = VGroup(*[Rectangle(width=ax.c2p(1, 0)[0] - ax.c2p(0, 0)[0], height=ax.c2p(0, 1 / n)[1] - ax.c2p(0, 0)[1],
                                  color=C3, fill_opacity=0.45, stroke_width=1).move_to(ax.c2p(n + 0.5, 1 / (2 * n))) for n in range(1, 8)])
        self.play(LaggedStart(*[FadeIn(b) for b in bars], lag_ratio=0.15), run_time=2)
        panel = side_panel(T("bars: 1 + 1/2 + 1/3 + …", MID, C3), T("area under 1/x from 1 to ∞ = ∞", MID, C1),
                           T("bars hold more → Σ 1/n diverges", MID, HI), T("Σ 1/nᵖ converges ⇔ p > 1", MID, C2), center_x=3.8)
        self.play(Write(panel[0]))
        self.caption("Each bar n has width 1 and height 1/n, sitting above the curve.")
        self.play(Write(panel[1]))
        self.play(Write(panel[2]))
        self.caption("Series and integral both converge or both diverge.")
        g2 = ax.plot(lambda x: 1 / x ** 2, x_range=[0.92, 8], color=C2, stroke_width=4)
        self.play(Create(g2), Write(panel[3]))
        self.caption("1/x² has finite area, so Σ 1/n² converges.", color=HI, wait=2.5)
        self.ending("What function matches your terms, and is it decreasing?")
