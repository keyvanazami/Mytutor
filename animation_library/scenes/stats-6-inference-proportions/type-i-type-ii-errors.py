import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "type-i-type-ii-errors",
    "title": "Type I and Type II errors and power",
    "courses": ["AP Statistics"],
    "unit": "Stats 6: Inference for categorical data: proportions",
    "ced_topics": ["6.7"],
    "concept": "A Type I error rejects a true H0 (probability α); a Type II error fails to reject a false H0 (probability β); power = 1 − β is the chance of correctly rejecting, and it grows with larger n, larger α or a bigger true effect",
    "description": "A 2 by 2 grid of truth versus decision names the two mistakes, then two overlapping curves (H0 true and Ha true) share a cutoff: the H0 tail past it is α, the Ha area before it is β, the rest is power; sliding the Ha curve right or narrowing both (bigger n) shrinks β.",
    "tags": ["Type I error", "Type II error", "power", "alpha", "beta", "significance level", "false positive", "false negative", "consequences of errors", "increase power", "sample size"],
    "aliases": ["type 1 vs type 2 error", "what is power of a test", "how to increase power"],
    "example": "drug trial: reject H0 that the drug does nothing",
}


class TypeITypeIIErrors(BoardScene):
    def construct(self):
        self.title("Type I and Type II errors")
        W, H = 3.0, 0.85
        heads = [("", 0, 0), ("H0 true", 0, 1), ("H0 false", 0, 2), ("reject H0", 1, 0), ("fail to reject", 2, 0)]
        cells = [("Type I error (α)", 1, 1, C3), ("correct: power", 1, 2, C2), ("correct", 2, 1, C2), ("Type II error (β)", 2, 2, C3)]
        origin = np.array([-4.2, 2.0, 0])
        grid = VGroup()
        def at(r, c):
            return origin + np.array([c * W, -r * H, 0])
        for r in range(3):
            for c in range(3):
                grid.add(Rectangle(width=W, height=H, stroke_color=GREY_B, stroke_width=2).move_to(at(r, c)))
        txt = VGroup(*[T(s, SMALL, HI).move_to(at(r, c)) for s, r, c in heads if s])
        self.play(Create(grid), Write(txt), run_time=1.3)
        for s, r, c, col in cells:
            self.play(Write(T(s, SMALL, col).move_to(at(r, c))), run_time=0.6)
        self.caption("Type I: convict an innocent H0. Type II: miss a real effect.", wait=2)
        self.clear_board()

        ax = Axes(x_range=[-3.5, 6.5, 1], y_range=[0, 0.45, 0.1], x_length=11, y_length=3.2,
                  axis_config={"color": GREY_B, "include_tip": False, "include_numbers": False},
                  y_axis_config={"stroke_opacity": 0, "include_ticks": False}).move_to([0, -0.9, 0])
        shift = ValueTracker(2.8)
        scale = ValueTracker(1.0)
        cut = lambda: 1.645 * scale.get_value()
        h0 = always_redraw(lambda: ax.plot(lambda x: normal_pdf(x / scale.get_value()) / scale.get_value(), x_range=[-3.5, 6.5], color=C1, stroke_width=3))
        ha = always_redraw(lambda: ax.plot(lambda x: normal_pdf((x - shift.get_value()) / scale.get_value()) / scale.get_value(), x_range=[-3.5, 6.5], color=C4, stroke_width=3))
        a_area = always_redraw(lambda: ax.get_area(h0, x_range=[cut(), 6.5], color=C3, opacity=0.8))
        b_area = always_redraw(lambda: ax.get_area(ha, x_range=[-3.5, cut()], color=GREY_B, opacity=0.5))
        cline = always_redraw(lambda: DashedLine(ax.c2p(cut(), 0), ax.c2p(cut(), 0.44), color=HI))
        l0 = T("if H0 true", SMALL, C1).move_to(ax.c2p(-1.8, 0.42))
        la = T("if Ha true", SMALL, C4).move_to(ax.c2p(4.6, 0.42))
        self.play(Create(h0), Create(ha), Write(l0), Write(la), run_time=1.3)
        self.play(Create(cline))
        self.caption("Reject H0 for results past the cutoff.", wait=1)
        key = side_panel(row(T("orange:", SMALL, C3), T("α = Type I", SMALL)), row(T("grey:", SMALL, GREY_A), T("β = Type II", SMALL)),
                         T("power = 1 − β", SMALL, C2), center_x=0, width=10, top=2.6, buff=0.15)
        key.arrange(RIGHT, buff=0.6).move_to([0, 2.3, 0])
        self.play(FadeIn(a_area), FadeIn(b_area), Write(key), run_time=1.2)
        self.caption("The two errors trade off around the cutoff.", wait=1.3)
        self.play(shift.animate.set_value(4.0), run_time=1.5)
        self.caption("A bigger true effect: β shrinks, power grows.", wait=1.2)
        self.play(shift.animate.set_value(2.8), run_time=0.8)
        self.play(scale.animate.set_value(0.6), run_time=1.5)
        self.caption("A bigger sample narrows both curves: more power too.", color=HI, wait=2)
        self.ending("Say which error is worse in this context, and why.")
