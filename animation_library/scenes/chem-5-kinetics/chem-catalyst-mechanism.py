import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-catalyst-mechanism",
    "title": "Reaction mechanisms, intermediates and catalysts",
    "courses": ["AP Chemistry"],
    "unit": "Chem 5: Kinetics",
    "ced_topics": ["5.7", "5.8", "5.10", "5.11"],
    "concept": "A mechanism's elementary steps add to the overall reaction; an intermediate is made then used up, a catalyst is used then regenerated, the slow step sets the rate law, and the catalyzed path has a lower activation energy with one hump per step",
    "description": "The two steps of the iodide-catalyzed decomposition of H₂O₂ are written: H₂O₂ + I⁻ → H₂O + IO⁻ (slow) and H₂O₂ + IO⁻ → H₂O + O₂ + I⁻ (fast); IO⁻ is crossed out as an intermediate (made, then used) and I⁻ as a catalyst (used, then regenerated), leaving 2 H₂O₂ → 2 H₂O + O₂ and rate = k[H₂O₂][I⁻] from the slow step; then an energy profile shows the single high uncatalyzed hump and the lower two-hump catalyzed path with the intermediate in the valley.",
    "tags": ["reaction mechanism", "elementary steps", "intermediate", "catalyst", "rate-determining step", "slow step rate law", "multistep energy profile", "lower activation energy", "H2O2 iodide", "catalysis"],
    "aliases": ["how do I tell a catalyst from an intermediate", "how do I get the rate law from a mechanism", "how does a catalyst speed up a reaction"],
    "example": "H₂O₂ + I⁻ → H₂O + IO⁻ (slow); H₂O₂ + IO⁻ → H₂O + O₂ + I⁻ (fast)",
}


def cos_path(pts):
    """Smooth curve through key points with flat tangents at each one."""
    def f(x):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x0 <= x <= x1:
                t = (x - x0) / (x1 - x0)
                return y0 + (y1 - y0) * (1 - np.cos(PI * t)) / 2
        return pts[-1][1] if x > pts[-1][0] else pts[0][1]
    return f


class ChemCatalystMechanism(BoardScene):
    def construct(self):
        self.title("Mechanisms and catalysts")
        s = 30
        st1 = row(T("1 (slow):", s, GREY_A), T("H₂O₂", s), T("+", s), T("I⁻", s, C3), T("→", s), T("H₂O", s), T("+", s),
                  T("IO⁻", s, C4))
        st2 = row(T("2 (fast):", s, GREY_A), T("H₂O₂", s), T("+", s), T("IO⁻", s, C4), T("→", s), T("H₂O", s), T("+", s),
                  T("O₂", s), T("+", s), T("I⁻", s, C3))
        VGroup(st1, st2).arrange(DOWN, buff=0.4, aligned_edge=LEFT).move_to([-1.4, 1.9, 0])
        self.play(Write(st1), run_time=1.1)
        self.play(Write(st2), run_time=1.1)
        self.caption("Two elementary steps add up to the reaction.", wait=0.5)
        x_int = VGroup(*[Line(m.get_corner(DL), m.get_corner(UR), color=C4, stroke_width=5) for m in (st1[7], st2[3])])
        x_cat = VGroup(*[Line(m.get_corner(DL), m.get_corner(UR), color=C3, stroke_width=5) for m in (st1[3], st2[9])])
        li = T("IO⁻ intermediate: made, then used", 28, C4)
        lc = T("I⁻ catalyst: used, then made again", 28, C3)
        notes = VGroup(li, lc).arrange(DOWN, buff=0.2, aligned_edge=LEFT).move_to([-0.5, 0.25, 0])
        self.play(Create(x_int), FadeIn(li))
        self.play(Create(x_cat), FadeIn(lc))
        self.caption("Cancel what appears on both sides.", wait=0.5)
        ov = T("overall: 2 H₂O₂ → 2 H₂O + O₂", MID, HI).move_to([0, -0.95, 0])
        rl = T("rate = k[H₂O₂][I⁻]   (from the slow step)", MID, C2).move_to([0, -1.75, 0])
        self.play(Write(ov))
        self.play(Write(rl))
        self.caption("The slow step sets the rate law.", wait=1.0)
        self.play(*[FadeOut(m) for m in (st1, st2, x_int, x_cat, notes, ov, rl)], run_time=0.6)

        ax = Axes(x_range=[0, 8, 1], y_range=[0, 170, 20], x_length=9.0, y_length=4.8,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.18,
                               "include_ticks": False})
        ax.move_to([-0.6, 0.0, 0])
        P = lambda x, e: ax.c2p(x, e + 70)  # noqa: E731
        yl = T("energy", 24, GREY_A).next_to(ax.y_axis.get_end(), RIGHT, buff=0.15)
        xl = T("reaction progress →", 24, GREY_A).next_to(ax.x_axis, DOWN, buff=0.1).align_to(ax.x_axis, RIGHT)
        unc = cos_path([(0, 0), (1, 0), (4, 85), (7, -55), (8, -55)])
        cat = cos_path([(0, 0), (1, 0), (3.4, 50), (4.2, 15), (5.0, 30), (7, -55), (8, -55)])
        cu = DashedVMobject(ax.plot(lambda v: unc(v) + 70, x_range=[0, 8, 0.02], color=GREY_A, stroke_width=4), num_dashes=60)
        cc = ax.plot(lambda v: cat(v) + 70, x_range=[0, 8, 0.02], color=C2, stroke_width=5)
        self.play(Create(ax), FadeIn(yl), FadeIn(xl), run_time=0.7)
        self.play(Create(cu), run_time=1.2)
        ul = T("uncatalyzed", 26, GREY_A).next_to(P(4, 85), RIGHT, buff=0.2)
        self.play(FadeIn(ul))
        self.play(Create(cc), run_time=1.6)
        cl = T("catalyzed", 26, C2).move_to(P(1.5, 45))
        il = T("intermediate", 26, C4).next_to(P(4.2, 15), DOWN, buff=0.25)
        h1 = T("step 1", 24, C2).next_to(P(3.4, 50), UP, buff=0.1)
        h2 = T("step 2", 24, C2).next_to(P(5.0, 30), UP, buff=0.1)
        self.play(FadeIn(cl), FadeIn(il), FadeIn(h1), FadeIn(h2))
        self.caption("Catalyst: a new path with a lower Ea.", wait=0.8)
        self.play(Indicate(h1, color=HI), Flash(P(3.4, 50), color=HI))
        self.caption("One hump per step; the tallest is the slow step.", wait=1.4)
        self.ending("Which species in your mechanism cancel out?")
