import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-capital-flows-exchange",
    "title": "Real interest rates, capital flows, the exchange rate and net exports",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 6: Open Economy: International Trade and Finance",
    "ced_topics": ["6.4", "6.5", "6.6"],
    "concept": "Financial capital flows toward the country with the relatively higher real interest rate; expansionary monetary policy lowers the domestic real interest rate, capital flows out, demand for the currency falls so it depreciates, exports become cheaper abroad, net exports rise and aggregate demand rises further",
    "description": "Step by step: the central bank buys bonds, the US real interest rate falls from 4% to 2% (a bar shrinks) while the euro area stays at 3%; coins of financial capital flow from the US box to the euro-area box; a small market-for-dollars graph shows demand for dollars shifting left and the dollar depreciating; then boxes light up: US exports cheaper → net exports ↑ → AD ↑.",
    "tags": ["international capital flows", "real interest rate differential", "capital outflow", "currency depreciation", "monetary policy open economy", "net exports", "exchange rate", "aggregate demand", "foreign exchange market", "hot money"],
    "aliases": ["how do interest rates affect exchange rates", "what happens to net exports after expansionary monetary policy", "why does capital flow to higher interest rates"],
    "example": "US real rate 4% → 2%, euro area 3%: capital flows out, dollar depreciates, net exports rise",
}


class EconCapitalFlowsExchange(BoardScene):
    def construct(self):
        self.title("Interest rates and capital flows")
        us = box("US", C1, MID, width=2.2, height=0.9).move_to([-5.0, 1.9, 0])
        eu = box("Euro area", C3, MID, width=2.6, height=0.9).move_to([-1.4, 1.9, 0])
        self.play(FadeIn(us), FadeIn(eu))
        floor = Line([-6.2, -1.6, 0], [-0.2, -1.6, 0], color=GREY_B, stroke_width=2)
        unit = 0.6
        bu = Rectangle(width=1.0, height=4 * unit, stroke_width=0, fill_color=C1, fill_opacity=0.75).move_to([-5.0, -1.6 + 2 * unit, 0])
        be = Rectangle(width=1.0, height=3 * unit, stroke_width=0, fill_color=C3, fill_opacity=0.75).move_to([-1.4, -1.6 + 1.5 * unit, 0])
        tu = T("4%", SMALL, C1).next_to(bu, UP, buff=0.08)
        te = T("3%", SMALL, C3).next_to(be, UP, buff=0.08)
        rl = T("real interest rate", 22, GREY_A).next_to(floor, DOWN, buff=0.15)
        self.play(Create(floor), GrowFromEdge(bu, DOWN), GrowFromEdge(be, DOWN), FadeIn(tu), FadeIn(te), FadeIn(rl))
        self.caption("Savers send money where real returns are higher.", wait=1.0)
        bu2 = Rectangle(width=1.0, height=2 * unit, stroke_width=0, fill_color=C1, fill_opacity=0.75).move_to([-5.0, -1.6 + unit, 0])
        tu2 = T("2%", SMALL, C1).next_to(bu2, UP, buff=0.08)
        self.caption("The Fed buys bonds: the US real rate falls to 2%.", color=C1, wait=0.2)
        self.play(ReplacementTransform(bu, bu2), ReplacementTransform(tu, tu2), run_time=1.2)
        coins = VGroup(*[Circle(radius=0.15, color=HI, fill_opacity=0.8, fill_color=HI).move_to([-4.6 + 0.35 * i, 0.8, 0]) for i in range(4)])
        cl = T("capital →", 22, HI).move_to([-3.2, 1.25, 0])
        self.play(FadeIn(coins), FadeIn(cl))
        self.play(LaggedStart(*[c.animate.move_to([-2.5 + 0.35 * i, 0.95, 0]) for i, c in enumerate(coins)], lag_ratio=0.15), run_time=1.5)
        self.caption("Financial capital flows out of the US.", color=HI, wait=0.8)

        ax, labs = econ_axes("$", "€ per $", x_len=4.0, y_len=2.9, size=20)
        VGroup(ax, labs).move_to([3.7, 0.9, 0])
        d = line_on(ax, (1, 9), (8.6, 1.4), C1, "D$", size=20)
        s = line_on(ax, (1.4, 1.4), (8.6, 8.6), C2, "S$", size=20)
        self.play(Create(ax), FadeIn(labs), Create(d), Create(s))
        d2 = line_on(ax, (0.5, 7.2), (6.8, 0.9), C1, "D$₂", size=20)
        dot = Dot(ax.c2p(5, 5), color=HI, radius=0.08)
        self.add(dot, d.copy().set_opacity(0.3))
        self.play(ReplacementTransform(d, d2), dot.animate.move_to(ax.c2p(3.85, 3.85)), run_time=1.4)
        dep = T("dollar depreciates", 22, HI).next_to(ax, DOWN, buff=0.3)
        self.play(FadeIn(dep))
        self.caption("Less demand for dollars: the dollar depreciates.", color=HI, wait=0.8)
        chain, boxes, arrows = flow("US exports cheaper", "net exports ↑", "AD ↑", size=22, colors=[C2, C3, C4], buff=0.3)
        fit_width(chain, 6.2)
        chain.move_to([3.5, -1.9, 0])
        self.play(LaggedStart(*[FadeIn(b) for b in boxes], lag_ratio=0.3), LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.3), run_time=1.6)
        self.caption("Cheaper exports raise net exports and AD.", color=C4, wait=1.6)
        self.ending("Which country's real rate is higher in your problem?")
