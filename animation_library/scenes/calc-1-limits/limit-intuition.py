import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "limit-intuition",
    "title": "What a limit means",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 1: Limits and continuity",
    "ced_topics": ["1.2", "1.3", "1.5"],
    "concept": "the limit of f(x) as x approaches a is the value f(x) gets close to, even if f(a) itself is missing or different",
    "description": "A graph with a hole at x = 2. Points slide in from the left and from the right; their heights close in on 4 although f(2) is not defined.",
    "tags": ["limit", "limits", "approaching", "hole", "removable discontinuity", "limit notation", "graph"],
    "aliases": ["what does lim mean", "limit from a graph", "limit at a hole"],
    "example": "f(x) = (x² − 4)/(x − 2), limit 4 at x = 2",
}


class LimitIntuition(BoardScene):
    def construct(self):
        self.title("What does a limit mean?")
        ax, nums = board_axes((-1, 4, 1), (-1, 6, 1), x_len=7, y_len=4.8)
        VGroup(ax, nums).shift(LEFT * 2.3 + DOWN * 0.3)
        f = lambda x: x + 2
        curve = ax.plot(f, x_range=[-0.8, 3.6], color=C1, stroke_width=4)
        hole = Circle(radius=0.09, color=C1, stroke_width=4).set_fill(BOARD, 1).move_to(ax.c2p(2, 4))
        self.play(Create(ax), FadeIn(nums), Create(curve), run_time=1.5)
        self.play(FadeIn(hole))
        self.caption("This graph has a hole at x = 2: f(2) is not defined.")

        xl = ValueTracker(0.2)
        xr = ValueTracker(3.6)
        dl = always_redraw(lambda: Dot(ax.c2p(xl.get_value(), f(xl.get_value())), color=HI))
        dr = always_redraw(lambda: Dot(ax.c2p(xr.get_value(), f(xr.get_value())), color=C3))
        hl = always_redraw(lambda: DashedLine(ax.c2p(xl.get_value(), 0), ax.c2p(xl.get_value(), f(xl.get_value())), color=HI, stroke_width=2))
        hr = always_redraw(lambda: DashedLine(ax.c2p(xr.get_value(), 0), ax.c2p(xr.get_value(), f(xr.get_value())), color=C3, stroke_width=2))
        read = always_redraw(lambda: side_panel(
            T(f"x = {xl.get_value():.3f}  →  f(x) = {f(xl.get_value()):.3f}", SMALL, HI),
            T(f"x = {xr.get_value():.3f}  →  f(x) = {f(xr.get_value()):.3f}", SMALL, C3),
            width=5.4,
        ))
        self.add(hl, hr, dl, dr, read)
        self.caption("Walk toward x = 2 from both sides…", wait=0.3)
        self.play(xl.animate.set_value(1.9), xr.animate.set_value(2.1), run_time=3)
        self.play(xl.animate.set_value(1.999), xr.animate.set_value(2.001), run_time=2)
        self.caption("…the heights close in on 4.", wait=1.5)
        lim = side_panel(T("lim f(x) = 4\nas x → 2", BIG, HI), top=0.6)
        self.play(Write(lim))
        self.caption("The limit is where f(x) is heading, not what f(2) is.", color=HI, wait=2.5)
        self.ending("Where are the heights heading in your problem?")
