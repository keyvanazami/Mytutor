import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "inverse-functions",
    "title": "Inverse functions",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 2: Exponential and logarithmic functions",
    "ced_topics": ["P 2.8"],
    "concept": "inverse functions undo each other: swap x and y and solve; the graph reflects over y = x; a function needs to be one-to-one (horizontal line test) to have an inverse",
    "description": "Points of f(x) = 2x + 1 are reflected over y = x by swapping coordinates; the algebra (swap x and y, solve) gives f⁻¹(x) = (x − 1)/2, and a horizontal line test shows why x² needs a restricted domain.",
    "tags": ["inverse function", "f inverse", "swap x and y", "reflection over y = x", "one-to-one", "horizontal line test", "undo", "restricted domain"],
    "aliases": ["find the inverse", "does it have an inverse", "inverse graph"],
    "example": "f(x) = 2x + 1",
}


class InverseFunctions(BoardScene):
    def construct(self):
        self.title("Inverse functions undo each other")
        ax, nums = board_axes((-2, 5, 1), (-2, 5, 1), x_len=5.4, y_len=5.4, size=18)
        VGroup(ax, nums).shift(LEFT * 3.4 + DOWN * 0.3)
        mirror = DashedLine(ax.c2p(-2, -2), ax.c2p(5, 5), color=GREY_B)
        f = ax.plot(lambda x: 2 * x + 1, x_range=[-1.5, 2], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(nums), Create(f), Create(mirror), run_time=1.5)
        pts = [(0, 1), (1, 3), (-1, -1)]
        dots = VGroup(*[Dot(ax.c2p(a, b), color=C1) for a, b in pts])
        swapped = VGroup(*[Dot(ax.c2p(b, a), color=C2) for a, b in pts])
        self.play(FadeIn(dots))
        self.caption("Swap each point's x and y…", wait=0.5)
        self.play(*[TransformFromCopy(d, s, path_arc=-1) for d, s in zip(dots, swapped)], run_time=1.5)
        inv = ax.plot(lambda x: (x - 1) / 2, x_range=[-1.5, 5], color=C2, stroke_width=4)
        self.play(Create(inv))
        self.caption("…the graph flips over the line y = x.")
        panel = side_panel(T("y = 2x + 1", MID, C1), T("swap:  x = 2y + 1", MID), T("solve:  y = (x − 1)/2", MID, C2),
                           T("f⁻¹(f(x)) = x", MID, HI), center_x=3.6)
        for p in panel:
            self.play(Write(p))
            self.wait(0.5)
        self.caption("Needs one-to-one: each output from only one input.", color=HI, wait=2.5)
        self.ending("Swap x and y in yours, then solve for y.")
