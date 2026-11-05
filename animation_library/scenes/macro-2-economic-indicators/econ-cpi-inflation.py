import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-cpi-inflation",
    "title": "CPI from a market basket, the inflation rate and real vs nominal",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 2: Economic Indicators and the Business Cycle",
    "ced_topics": ["2.4", "2.5", "2.6"],
    "concept": "The consumer price index compares the cost of a fixed market basket with its cost in a base year (CPI = current cost ÷ base cost × 100); the inflation rate is the percent change in the CPI, and a real value removes inflation, so real change ≈ nominal change − inflation",
    "description": "A basket of 10 pizzas and 5 movie tickets costs 200 dollars in the base year (12 and 16 dollars each) and 220 dollars this year (13 and 18 dollars); the two cost bars are drawn, CPI = 220 ÷ 200 × 100 = 110, next year's CPI of 115.5 gives inflation (115.5 − 110) ÷ 110 = 5%, and a 3% raise becomes a real wage change of about −2%.",
    "tags": ["consumer price index", "CPI", "market basket", "base year", "inflation rate", "percent change in CPI", "real vs nominal", "real wage", "price index", "cost of living"],
    "aliases": ["how to calculate CPI", "how to find the inflation rate from CPI", "what is a real wage"],
    "example": "basket 200 dollars (base) → 220 dollars: CPI 110; next year 115.5 → 5% inflation; 3% raise = −2% real",
}


class EconCpiInflation(BoardScene):
    def construct(self):
        self.title("CPI and inflation")
        ax, nums = board_axes((0, 3, 1), (0, 250, 50), x_len=4.6, y_len=4.4, numbers=False, x_label="", y_label="")
        ax.move_to([-3.6, -0.3, 0])
        ynums = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(0, v), LEFT, buff=0.1) for v in (50, 100, 150, 200, 250)])
        self.play(Create(ax), FadeIn(ynums), run_time=0.8)
        tab, _ = grid_table([["", "base yr", "this yr"], ["10 pizzas", "10 × 12", "10 × 13"], ["5 tickets", "5 × 16", "5 × 18"],
                             ["basket", "$200", "$220"]], size=22, row_height=0.55)
        tab.move_to([3.4, 1.4, 0])
        self.play(FadeIn(tab))
        self.caption("Price the same basket in two years.", wait=0.8)

        def bar(x, parts, cols):
            g, y = VGroup(), 0
            for v, c in zip(parts, cols):
                p0, p1 = ax.c2p(x - 0.3, y), ax.c2p(x + 0.3, y + v)
                g.add(Rectangle(width=p1[0] - p0[0], height=p1[1] - p0[1], stroke_color=BOARD, stroke_width=2,
                                fill_color=c, fill_opacity=0.8).move_to((p0 + p1) / 2))
                y += v
            return g
        b0, b1 = bar(1, [120, 80], [C1, C2]), bar(2, [130, 90], [C1, C2])
        l0 = T("base $200", 22).next_to(b0, UP, buff=0.08)
        l1 = T("now $220", 22, HI).next_to(b1, UP, buff=0.08)
        self.play(GrowFromEdge(b0, DOWN), FadeIn(l0))
        self.play(GrowFromEdge(b1, DOWN), FadeIn(l1))
        self.caption("The same basket costs $20 more.", wait=0.6)
        cpi = row(T("CPI = ", MID), frac("220", "200", MID), T(" × 100 = 110", MID, HI))
        cpi.move_to([3.4, -0.6, 0])
        self.play(Write(cpi))
        self.caption("CPI: this year's cost over base cost, times 100.", color=HI, wait=1.2)
        inf = row(T("next CPI 115.5:", SMALL), frac("115.5 − 110", "110", SMALL), T("= 5%", SMALL, C3))
        inf.move_to([3.4, -2.0, 0])
        self.play(Write(inf))
        self.caption("Inflation rate: the percent change in the CPI.", color=C3, wait=1.2)
        self.play(FadeOut(tab))
        real = side_panel(T("Your pay rises 3%,", SMALL), T("prices rise 5%:", SMALL),
                          T("real wage ≈ 3% − 5% = −2%", SMALL, C4), center_x=3.4, width=5.6, top=2.6)
        self.play(Write(real))
        self.caption("Real change ≈ nominal change − inflation.", color=C4, wait=1.6)
        self.ending("Which year is the base year in your problem?")
