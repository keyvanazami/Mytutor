import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "improper-integrals",
    "title": "Improper integrals",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 6: Integration and accumulation of change",
    "ced_topics": ["6.13"],
    "concept": "improper integrals: an infinite limit or an infinite discontinuity is handled with a limit of ordinary integrals; it converges if that limit is finite",
    "description": "The area under 1/x² from 1 to b is shaded as b slides right; the area 1 − 1/b approaches 1 (converges), while the area under 1/x grows like ln b without bound (diverges).",
    "tags": ["improper integral", "converge", "diverge", "infinite limit of integration", "limit", "area to infinity", "p-integral", "1/x^2"],
    "aliases": ["integral to infinity", "does the integral converge", "infinite area"],
    "example": "∫₁^∞ 1/x² dx = 1, ∫₁^∞ 1/x dx diverges",
}


class ImproperIntegrals(BoardScene):
    def construct(self):
        self.title("Improper integrals: area out to ∞")
        ax, nums = board_axes((0, 10, 2), (0, 1.5, 0.5), x_len=7, y_len=3.6, size=20)
        VGroup(ax, nums).shift(LEFT * 2.6 + DOWN * 0.3)
        g = ax.plot(lambda x: 1 / x ** 2, x_range=[0.82, 10], color=C1, stroke_width=4)
        h = ax.plot(lambda x: 1 / x, x_range=[0.67, 10], color=C3, stroke_width=3)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)
        b = ValueTracker(2)
        sh = always_redraw(lambda: ax.get_area(g, x_range=[1, b.get_value()], color=C2, opacity=0.5))
        read = always_redraw(lambda: side_panel(T(f"b = {b.get_value():.0f}", MID),
                                                T(f"area = 1 − 1/b = {1 - 1 / b.get_value():.3f}", MID, C2),
                                                center_x=4.4, width=4.6))
        self.add(sh, read)
        self.caption("Shade from 1 to b under 1/x², and let b grow.", wait=0.2)
        self.play(b.animate.set_value(10), run_time=4)
        res = side_panel(T("limit = 1: converges", MID, HI), T("1/x: ln b → ∞, diverges", MID, C3), top=0.3, center_x=4.4, width=4.6)
        self.play(Write(res[0]))
        self.caption("The area approaches 1: a finite answer.")
        self.play(Create(h), Write(res[1]))
        self.caption("1/x shrinks too slowly: its area keeps growing.", wait=2)
        self.caption("Replace ∞ (or the bad point) by b, integrate, take the limit.", color=HI, wait=2.5)
        self.ending("Where is your integral improper?")
