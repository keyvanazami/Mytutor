import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "function-transformations",
    "title": "Transformations of functions",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 1: Polynomial and rational functions",
    "ced_topics": ["P 1.12"],
    "concept": "transformations: a·f(b(x − h)) + k shifts right by h and up by k, stretches vertically by a and horizontally by 1/b; reflections when a or b is negative",
    "description": "Starting from y = x², the graph shifts right 2 (x − 2), up 1 (+1), stretches vertically by 2, then reflects over the x-axis, with the formula updating at each step.",
    "tags": ["transformations", "shift", "translation", "vertical stretch", "horizontal stretch", "reflection", "parent function", "graph transformations", "h and k"],
    "aliases": ["shift the graph", "why does x minus 2 move right", "a f(b(x - h)) + k"],
    "example": "x² → 2(x − 2)² + 1 → −2(x − 2)² + 1",
}


class FunctionTransformations(BoardScene):
    def construct(self):
        self.title("Transformations")
        ax, nums = board_axes((-3, 5, 1), (-4, 5, 1), x_len=6.4, y_len=5, size=18)
        VGroup(ax, nums).shift(LEFT * 3 + DOWN * 0.3)
        self.play(Create(ax), FadeIn(nums))
        def clip(fn):
            xs = [x for x in np.linspace(-3, 5, 801) if -4 <= fn(x) <= 5]
            return ax.plot(fn, x_range=[xs[0], xs[-1]], color=C1, stroke_width=4)
        steps = [
            (lambda x: x * x, "y = x²", "Start with the parent graph."),
            (lambda x: (x - 2) ** 2, "y = (x − 2)²", "x − 2: shift RIGHT 2 (x must be 2 bigger)."),
            (lambda x: (x - 2) ** 2 + 1, "y = (x − 2)² + 1", "+ 1 outside: shift UP 1."),
            (lambda x: 2 * (x - 2) ** 2 + 1, "y = 2(x − 2)² + 1", "× 2 outside: stretch vertically by 2."),
            (lambda x: -2 * (x - 2) ** 2 + 1, "y = −2(x − 2)² + 1", "Negative a: reflect over the horizontal line."),
        ]
        ghost = clip(steps[0][0]).set_stroke(opacity=0.3)
        cur = None
        lab = None
        for fn, text, note in steps:
            g = clip(fn)
            l = side_panel(T(text, BIG, HI), center_x=3.8)
            if cur is None:
                self.play(Create(g), Write(l))
                self.add(ghost)
            else:
                self.play(ReplacementTransform(cur, g), ReplacementTransform(lab, l), run_time=1.5)
            cur, lab = g, l
            self.caption(note, wait=1.5)
        rule = side_panel(T("a · f(b(x − h)) + k", MID, C2), T("inside → sideways (opposite)", SMALL), T("outside → up/down (as written)", SMALL), top=0.6, center_x=3.8)
        self.play(Write(rule))
        self.caption("Inside changes move x the opposite way.", color=HI, wait=2.5)
        self.ending("Which changes are inside and outside in yours?")
