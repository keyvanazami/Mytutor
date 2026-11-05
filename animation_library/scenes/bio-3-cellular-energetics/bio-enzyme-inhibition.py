import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-enzyme-inhibition",
    "title": "Enzyme activity: competitive and noncompetitive inhibitors",
    "courses": ["AP Biology"],
    "unit": "Bio 3: Cellular Energetics",
    "ced_topics": ["3.1"],
    "concept": "A substrate binds an enzyme's complementary active site; a competitive inhibitor occupies the active site and can be outcompeted by more substrate (same maximum rate), while a noncompetitive (allosteric) inhibitor binds elsewhere, changes the active site's shape and lowers the maximum rate no matter how much substrate is added",
    "description": "A cartoon enzyme with a notch-shaped active site: a substrate drops in and is split into two products, and a rate vs substrate concentration curve rises and levels off at Vmax. A competitive inhibitor with the same shape takes the active site and the new curve rises more slowly but still approaches the same Vmax. Then a noncompetitive inhibitor plugs a second (allosteric) site underneath, the active site warps, the substrate no longer fits, and the third curve levels off at a lower maximum.",
    "tags": ["enzyme inhibition", "competitive inhibitor", "noncompetitive inhibitor", "allosteric site", "active site", "enzyme substrate complex", "reaction rate vs substrate concentration", "Vmax", "enzyme specificity", "enzyme kinetics"],
    "aliases": ["difference between competitive and noncompetitive inhibition", "does adding more substrate overcome an inhibitor", "how does an inhibitor change the rate graph"],
    "example": "rate vs [substrate]: no inhibitor, competitive (same Vmax), noncompetitive (half Vmax)",
}

S = 1.3


def enz_pts(warp=False):
    notch = [(0.35, 0.6), (0.0, 0.1), (-0.35, 0.6)] if not warp else [(0.35, 0.6), (0.18, 0.32), (-0.35, 0.45)]
    pts = [(-1, -0.6), (0.2, -0.6), (0.2, -0.3), (0.55, -0.3), (0.55, -0.6), (1, -0.6), (1, 0.6), *notch, (-1, 0.6)]
    return [np.array([x * S, y * S, 0]) for x, y in pts]


def enzyme(warp=False):
    return Polygon(*enz_pts(warp), color=C1, stroke_width=4).set_fill(C1, 0.35)


def wedge(color):
    return Polygon(*[np.array([x * S, y * S, 0]) for x, y in [(-0.33, 0.6), (0.33, 0.6), (0.0, 0.13)]],
                   color=color, stroke_width=3).set_fill(color, 0.7)


class BioEnzymeInhibition(BoardScene):
    def construct(self):
        self.title("Enzymes and inhibitors")
        ec = np.array([-3.9, -0.6, 0])
        enz = enzyme().shift(ec)
        el = T("enzyme", SMALL, C1).next_to(enz, DOWN, buff=0.25)
        ax, ex = board_axes((0, 10, 2), (0, 10, 2), x_len=4.2, y_len=4.0, numbers=False,
                            x_label="", y_label="rate", size=22)
        VGroup(ax, ex).move_to([2.5, 0.35, 0])
        xl = T("[substrate]", 24, GREY_A).next_to(ax.x_axis, DOWN, buff=0.2)
        self.play(FadeIn(enz), Write(el), Create(ax), FadeIn(ex), Write(xl), run_time=1.2)

        site = ec + np.array([0, 0.0, 0])
        sub = wedge(C2).move_to(ec + np.array([0, 2.6, 0]))
        sl = T("substrate", SMALL, C2).next_to(sub, LEFT, buff=0.2)
        self.play(FadeIn(sub), Write(sl))
        fit = wedge(C2).shift(ec)
        self.play(FadeOut(sl), Transform(sub, fit), run_time=0.9)
        halves = VGroup(sub.copy().scale(0.5), sub.copy().scale(0.5))
        self.play(FadeOut(sub), halves[0].animate.move_to(ec + np.array([-1.6, 2.2, 0])),
                  halves[1].animate.move_to(ec + np.array([1.6, 2.2, 0])), run_time=0.8)
        self.play(FadeOut(halves), run_time=0.3)

        def mm(vmax, km):
            return lambda x: vmax * x / (km + x)
        c0 = ax.plot(mm(9, 1.0), x_range=[0, 10], color=C2, stroke_width=4)
        vm = DashedLine(ax.c2p(0, 9), ax.c2p(10, 9), color=GREY_A, stroke_width=2)
        vml = T("Vmax", 24, GREY_A).next_to(ax.c2p(0, 9), LEFT, buff=0.12)
        l0 = T("no inhibitor", 24, C2).next_to(ax.c2p(10, mm(9, 1.0)(10)), RIGHT, buff=0.1)
        self.play(Create(c0), Create(vm), Write(vml), Write(l0), run_time=1.2)
        self.caption("Substrate fits the active site and is changed.", wait=1.0)

        comp = wedge(C3).move_to(ec + np.array([-1.5, 2.4, 0]))
        cl = T("competitive", SMALL, C3).next_to(comp, UP, buff=0.12)
        self.play(FadeIn(comp), Write(cl))
        self.play(comp.animate.move_to(wedge(C3).shift(ec).get_center()), run_time=0.8)
        sub2 = wedge(C2).move_to(ec + np.array([1.2, 2.4, 0]))
        self.play(FadeIn(sub2))
        self.play(sub2.animate.shift(DOWN * 1.2 + LEFT * 0.6), run_time=0.4)
        self.play(sub2.animate.shift(UP * 1.2 + RIGHT * 0.6), run_time=0.4)
        c1 = ax.plot(mm(9, 4.0), x_range=[0, 10], color=C3, stroke_width=4)
        l1 = T("competitive", 24, C3).next_to(ax.c2p(10, mm(9, 4.0)(10)), RIGHT, buff=0.1)
        self.play(Create(c1), Write(l1), run_time=1.0)
        self.caption("Competitive: blocks the site; more substrate wins.", wait=1.3)
        self.caption("Same Vmax, just reached at higher [substrate].", wait=1.0)

        self.play(FadeOut(comp), FadeOut(cl), FadeOut(sub2))
        non = Square(0.35 * S, color=C4, stroke_width=3).set_fill(C4, 0.8).move_to(ec + np.array([0.375 * S, -2.0, 0]))
        nl = T("noncompetitive", SMALL, C4).next_to(non, RIGHT, buff=0.15)
        self.play(FadeIn(non), Write(nl), FadeOut(el))
        self.play(non.animate.move_to(ec + np.array([0.375 * S, -0.45 * S + 0.02, 0])), run_time=0.8)
        self.play(Transform(enz, enzyme(warp=True).shift(ec)), run_time=0.9)
        sub3 = wedge(C2).move_to(ec + np.array([0, 2.4, 0]))
        self.play(FadeIn(sub3))
        self.play(sub3.animate.shift(DOWN * 1.0), run_time=0.4)
        self.play(sub3.animate.shift(UP * 1.0), run_time=0.4)
        c2 = ax.plot(mm(4.5, 1.0), x_range=[0, 10], color=C4, stroke_width=4)
        l2 = T("noncompetitive", 24, C4).move_to(ax.c2p(6.8, 2.9))
        self.play(Create(c2), Write(l2), run_time=1.0)
        self.caption("Noncompetitive: binds elsewhere, warps the site.", wait=1.2)
        self.caption("More substrate can't fix that, so Vmax drops.", wait=1.4)
        self.ending("Where does the inhibitor bind in your problem?")
