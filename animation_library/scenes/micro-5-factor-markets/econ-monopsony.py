import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-monopsony",
    "title": "Monopsony: MRC above labor supply, fewer workers at a lower wage",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 5: Factor Markets",
    "ced_topics": ["5.4"],
    "concept": "A monopsonist, the only buyer of labor, must raise the wage for all workers to hire one more, so its marginal resource cost lies above the labor supply curve; it hires where MRC = MRP and pays the wage read off the supply curve, so it hires fewer workers at a lower wage than a competitive labor market",
    "description": "Labor supply W = 1 + L and MRP (labor demand) W = 10 − L are drawn; the MRC line W = 1 + 2L rises twice as steeply above supply; MRC = MRP at L = 3, a dashed line drops to the supply curve for the wage W = 4; dashed guides then show the competitive outcome L = 4.5, W = 5.5 for comparison, with arrows marking fewer workers and a lower wage.",
    "tags": ["monopsony", "marginal resource cost", "MRC above supply", "wage setter", "MRC = MRP", "monopsony wage", "labor market", "fewer workers lower wage", "factor market power", "minimum wage monopsony"],
    "aliases": ["why is MRC above supply for a monopsony", "how does a monopsony set the wage", "monopsony vs competitive labor market"],
    "example": "S: W = 1 + L, MRC = 1 + 2L, MRP = 10 − L: L = 3, W = 4 vs competitive L = 4.5, W = 5.5",
}


class EconMonopsony(BoardScene):
    def construct(self):
        self.title("Monopsony")
        ax, labs = econ_axes("Workers (L)", "Wage")
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        s = line_on(ax, (0, 1), (8.5, 9.5), C2, "S")
        mrp = line_on(ax, (0, 10), (9.4, 0.6), C1, "MRP = D")
        self.play(Create(s), Create(mrp))
        self.caption("The only employer in town faces the whole supply.", wait=0.8)
        p = side_panel(T("To hire one more worker,", SMALL), T("it must raise everyone's wage", SMALL),
                       T("→ MRC is above supply", SMALL, C3), center_x=4.1, width=5.0)
        mrc = line_on(ax, (0, 1), (4.4, 9.8), C3, "MRC")
        self.play(Write(p[:2]))
        self.play(TransformFromCopy(s, mrc), Write(p[2]), run_time=1.3)
        self.caption("So its marginal resource cost rises faster.", color=C3, wait=0.8)

        e = Dot(ax.c2p(3, 7), color=HI, radius=0.1)
        down = DashedLine(ax.c2p(3, 7), ax.c2p(3, 0), color=HI, stroke_width=3)
        wd = Dot(ax.c2p(3, 4), color=HI, radius=0.1)
        wg = DashedLine(ax.c2p(3, 4), ax.c2p(0, 4), color=HI, stroke_width=3)
        lm = T("Lm", 22, HI).next_to(ax.c2p(3, 0), DOWN, buff=0.1)
        wm = T("Wm", 22, HI).next_to(ax.c2p(0, 4), LEFT, buff=0.1)
        self.play(FadeIn(e, scale=2), Create(down), FadeIn(lm))
        self.caption("Hire where MRC = MRP...", color=HI, wait=0.4)
        self.play(FadeIn(wd), Create(wg), FadeIn(wm))
        self.caption("...but pay only the wage on the supply curve.", color=HI, wait=1.0)

        c = Dot(ax.c2p(4.5, 5.5), color=CHALK, radius=0.09)
        cg = dashed_to_axes(ax, 4.5, 5.5)
        lc = T("Lc", 22).next_to(ax.c2p(4.5, 0), DOWN, buff=0.1)
        wc = T("Wc", 22).next_to(ax.c2p(0, 5.5), LEFT, buff=0.1)
        p2 = side_panel(T("Monopsony: L = 3, W = 4", SMALL, HI), T("Competitive: L = 4.5, W = 5.5", SMALL),
                        T("fewer workers, lower wage", SMALL, C4), center_x=4.1, width=5.0)
        self.play(FadeOut(p), FadeIn(c), FadeIn(cg), FadeIn(lc), FadeIn(wc))
        self.play(Write(p2))
        self.caption("Compared with competition: fewer jobs, lower pay.", color=C4, wait=1.6)
        self.ending("In your problem, is the employer a wage taker or a monopsony?")
