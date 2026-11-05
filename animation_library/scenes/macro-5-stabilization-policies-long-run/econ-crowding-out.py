import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-crowding-out",
    "title": "Crowding out in the loanable funds market",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 5: Long-Run Consequences of Stabilization Policies",
    "ced_topics": ["5.4", "5.5"],
    "concept": "When the government runs a budget deficit it borrows in the loanable funds market, which increases the demand for loanable funds and raises the real interest rate; the higher rate discourages private investment (crowding out), which slows capital accumulation and long-run growth",
    "description": "Supply of loanable funds (saving) and demand (borrowing) meet at a real interest rate of 4%; the government borrows to fund a deficit, demand shifts right and the rate climbs to 6%; dashed guides then show private borrowing at the higher rate falling from 5 to 3 units on the old demand curve: private investment crowded out, and a chain shows less capital → slower growth.",
    "tags": ["crowding out", "loanable funds market", "real interest rate", "budget deficit", "government borrowing", "demand for loanable funds", "private investment", "national saving", "economic growth", "fiscal policy long run"],
    "aliases": ["what is crowding out", "how does a deficit affect interest rates", "loanable funds graph with government borrowing"],
    "example": "S: r = 2Q − 6, D₁: r = 9 − Q, D₂: r = 12 − Q: real rate 4% → 6%, private investment 5 → 3",
}


class EconCrowdingOut(BoardScene):
    def construct(self):
        self.title("Deficits and crowding out")
        ax, labs = econ_axes("Quantity of loanable funds", "Real interest rate")
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        labs[1].shift(RIGHT * (ax.get_left()[0] - 0.3 - labs[1].get_left()[0]))
        labs[0].shift(LEFT * 0.6)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        s = line_on(ax, (3.2, 0.4), (7.8, 9.6), C2, "S (saving)")
        d = line_on(ax, (0.5, 8.5), (8.5, 0.5), C1, "D₁")
        self.play(Create(s), Create(d))
        e = Dot(ax.c2p(5, 4), color=HI, radius=0.1)
        g = dashed_to_axes(ax, 5, 4)
        r1 = T("4%", 22, HI).next_to(ax.c2p(0, 4), LEFT, buff=0.1)
        self.play(FadeIn(e), FadeIn(g), FadeIn(r1))
        self.caption("Savers lend, borrowers invest: real rate 4%.", wait=1.0)
        d2 = line_on(ax, (3, 9), (9.6, 2.4), C1, "D₂")
        ghost = d.copy().set_opacity(0.3)
        self.add(ghost)
        p = side_panel(T("Government borrows", SMALL, C1), T("to pay for a deficit", SMALL, C1), center_x=4.2, width=4.8)
        self.play(Write(p), ReplacementTransform(d, d2), run_time=1.6)
        e2 = Dot(ax.c2p(6, 6), color=HI, radius=0.1)
        g2 = DashedLine(ax.c2p(6, 6), ax.c2p(0, 6), color=GREY_A, stroke_width=2)
        r2 = T("6%", 22, HI).next_to(ax.c2p(0, 6), LEFT, buff=0.1)
        self.play(e.animate.set_opacity(0.3), FadeIn(e2), Create(g2), FadeIn(r2))
        self.caption("More demand for loans: the real interest rate rises.", color=HI, wait=1.2)
        priv = Dot(ax.c2p(3, 6), color=C4, radius=0.11)
        pg = DashedLine(ax.c2p(3, 6), ax.c2p(3, 0), color=C4, stroke_width=3)
        arr = Arrow(ax.c2p(5, 0.6), ax.c2p(3, 0.6), buff=0, color=C4, stroke_width=5)
        p2 = side_panel(*[m.copy() for m in p], T("private borrowing at 6%:", SMALL, C4), T("investment 5 → 3", SMALL, C4),
                        center_x=4.2, width=4.8)
        self.play(FadeIn(priv), Create(pg), GrowArrow(arr), Write(p2[2:]))
        self.caption("Firms borrow less at 6%: investment is crowded out.", color=C4, wait=1.3)
        chain, boxes, arrows = flow("less capital", "slower growth", size=SMALL, colors=[C4, C3], buff=0.5)
        chain.move_to([4.2, -1.3, 0])
        self.play(FadeIn(chain))
        self.caption("Less capital today means slower growth later.", color=C3, wait=1.4)
        self.ending("Who is borrowing more in your problem?")
