import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-foreign-exchange-market",
    "title": "The foreign exchange market: appreciation, depreciation and net exports",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 6: Open Economy: International Trade and Finance",
    "ced_topics": ["6.2", "6.3", "6.4", "6.5"],
    "concept": "In the market for a currency, the price is the exchange rate (foreign currency per unit); when foreigners want more of a currency (for its goods or its higher interest rates) demand shifts right and the currency appreciates, the other currency depreciates, and the appreciating country's exports become more expensive abroad so its net exports fall",
    "description": "In the market for US dollars (yen per dollar on the vertical axis), demand and supply meet at 100 yen per dollar; US interest rates rise, Japanese investors want dollar assets, demand for dollars shifts right and the rate rises to 120 yen per dollar: the dollar appreciates and the yen depreciates; a chain then shows US goods cost more in Japan → US exports fall → US net exports fall.",
    "tags": ["foreign exchange market", "exchange rate", "appreciation", "depreciation", "demand for dollars", "supply of dollars", "currency market", "net exports", "interest rates and exchange rates", "yen per dollar"],
    "aliases": ["what makes a currency appreciate", "how to draw the foreign exchange market", "how does appreciation affect net exports"],
    "example": "market for dollars: 100 → 120 yen per dollar after US interest rates rise",
}


class EconForeignExchangeMarket(BoardScene):
    def construct(self):
        self.title("The market for dollars")
        ax, labs = econ_axes("Quantity of dollars", "Yen per dollar")
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        labs[1].shift(RIGHT * (ax.get_left()[0] - 0.3 - labs[1].get_left()[0]))
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        d = line_on(ax, (1, 9), (8.6, 1.4), C1, "D$")
        s = line_on(ax, (1.4, 1.4), (8.6, 8.6), C2, "S$")
        self.play(Create(d), Create(s))
        e = Dot(ax.c2p(5, 5), color=HI, radius=0.1)
        g = DashedLine(ax.c2p(5, 5), ax.c2p(0, 5), color=GREY_A, stroke_width=2)
        r1 = T("100", 22, HI).next_to(ax.c2p(0, 5), LEFT, buff=0.1)
        self.play(FadeIn(e), Create(g), FadeIn(r1))
        self.caption("The price of a dollar is paid in yen: 100 yen.", wait=1.0)
        p = side_panel(T("US interest rates rise", SMALL, C1), T("Japanese buy US bonds", SMALL, C1),
                       T("→ demand for $ ↑", SMALL, C1), center_x=4.1, width=5.0)
        self.play(Write(p))
        d2 = line_on(ax, (2.4, 9.6), (9.6, 2.4), C1, "D$₂")
        self.add(d.copy().set_opacity(0.3))
        self.play(ReplacementTransform(d, d2), run_time=1.5)
        e2 = Dot(ax.c2p(6, 6), color=HI, radius=0.1)
        g2 = DashedLine(ax.c2p(6, 6), ax.c2p(0, 6), color=GREY_A, stroke_width=2)
        r2 = T("120", 22, HI).next_to(ax.c2p(0, 6), LEFT, buff=0.1)
        self.play(e.animate.set_opacity(0.3), FadeIn(e2), Create(g2), FadeIn(r2))
        self.caption("More yen per dollar: the dollar appreciates.", color=HI, wait=1.0)
        self.caption("The yen depreciates: it buys fewer dollars.", wait=1.0)
        chain, boxes, arrows = flow("US goods pricier\nin Japan", "US exports ↓", "US net exports ↓", size=24,
                                    colors=[HI, C3, C4], buff=0.3, direction=DOWN)
        chain.move_to([4.1, -1.2, 0])
        self.play(FadeOut(p), LaggedStart(*[FadeIn(b) for b in boxes], lag_ratio=0.3), LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.3), run_time=1.8)
        self.caption("A stronger dollar lowers US net exports.", color=C4, wait=1.6)
        self.ending("Which currency is in demand in your problem?")
