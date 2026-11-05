import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-positive-externality",
    "title": "Positive externality: MSB above MPB, underproduction and a subsidy",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 6: Market Failure and the Role of Government",
    "ced_topics": ["6.1", "6.2", "6.4"],
    "concept": "When consumption benefits third parties, marginal social benefit (MSB) = marginal private benefit (MPB) + marginal external benefit, so the market (MPB = MSC) produces less than the socially optimal quantity (MSB = MSC), creating deadweight loss; a per-unit subsidy equal to the external benefit fixes it",
    "description": "For flu shots, private demand MPB: P = 7 − Q/2 meets supply MSC: P = 1 + Q/2 at Q = 6; the 3 dollar benefit to others lifts MSB to P = 10 − Q/2, which meets MSC at Q = 9; the triangle between Q = 6 and 9 fills as deadweight loss (½ × 3 × 3 = 4.5 dollars); a 3 dollar per-unit subsidy to buyers shifts MPB up onto MSB and the market reaches Q = 9.",
    "tags": ["positive externality", "marginal social benefit", "marginal private benefit", "MSB MPB", "underproduction", "subsidy", "deadweight loss", "vaccines education", "spillover benefit", "market failure"],
    "aliases": ["why does a positive externality cause underproduction", "how does a subsidy fix a positive externality", "draw MSB above MPB"],
    "example": "MPB: P = 7 − Q/2, MSB = MPB + 3, MSC: P = 1 + Q/2; market Q = 6, optimum Q = 9, subsidy 3 dollars",
}


class EconPositiveExternality(BoardScene):
    def construct(self):
        self.title("Positive externality")
        ax, labs = econ_axes()
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        s = line_on(ax, (0, 1), (9.6, 5.8), C2, "S = MSC")
        mpb = line_on(ax, (0, 7), (9.6, 2.2), C1, "MPB = D")
        self.play(Create(s), Create(mpb))
        m = Dot(ax.c2p(6, 4), color=C1, radius=0.1)
        mg = dashed_to_axes(ax, 6, 4)
        ml = T("Qmkt", 22, C1).next_to(ax.c2p(6, 0), DOWN, buff=0.1)
        self.play(FadeIn(m), FadeIn(mg), FadeIn(ml))
        self.caption("Buyers of flu shots count only their own benefit.", color=C1, wait=0.8)
        msb = VGroup(line_on(ax, (0, 10), (9.6, 5.2), C3), T("MSB", 24, C3).next_to(ax.c2p(3, 8.5), UP, buff=0.12))
        arr = Arrow(ax.c2p(2, 6.1), ax.c2p(2, 8.8), buff=0, color=C3, stroke_width=5)
        al = T("others protected: $3", 22, C3).next_to(arr, RIGHT, buff=0.08)
        self.play(GrowArrow(arr), FadeIn(al))
        self.play(TransformFromCopy(mpb, msb), run_time=1.3)
        self.caption("Others benefit too, so MSB is above MPB.", color=C3, wait=0.8)
        o = Dot(ax.c2p(9, 5.5), color=HI, radius=0.1)
        og = dashed_to_axes(ax, 9, 5.5)
        ol = T("Q*", 22, HI).next_to(ax.c2p(9, 0), UL, buff=0.1)
        self.play(FadeOut(arr), FadeOut(al), FadeIn(o), FadeIn(og), FadeIn(ol))
        self.caption("Best for society: MSB = MSC at Q* = 9.", color=HI, wait=1.0)
        dwl = Polygon(ax.c2p(6, 7), ax.c2p(6, 4), ax.c2p(9, 5.5), stroke_width=0, fill_color=C4, fill_opacity=0.75)
        p = side_panel(T("market makes 6, best is 9", SMALL, C1), T("units 7 to 9 are worth more", SMALL),
                       T("to society than they cost", SMALL), T("DWL = ½ × 3 × 3 = $4.50", SMALL, C4), T("Fix: per-unit subsidy of $3", SMALL, HI), center_x=4.3, width=4.6)
        self.play(FadeIn(dwl), Write(p[:4]))
        self.caption("Underproduction: deadweight loss.", color=C4, wait=1.3)
        self.play(Write(p[4]))
        self.play(mpb.animate.shift(ax.c2p(0, 3) - ax.c2p(0, 0)).set_opacity(0.0), FadeOut(dwl), FadeOut(m), FadeOut(mg), run_time=1.5)
        self.play(Indicate(o, color=HI, scale_factor=1.8))
        self.caption("The subsidy raises private benefit: Q rises to 9.", color=HI, wait=1.6)
        self.ending("Who else benefits in your problem, and by how much?")
