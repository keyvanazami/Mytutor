import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-bond-prices-interest-rates",
    "title": "Bond prices and interest rates move in opposite directions",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 4: Financial Sector",
    "ced_topics": ["4.1", "4.2"],
    "concept": "An existing bond pays a fixed amount of interest, so when market interest rates rise, new bonds pay more and the old bond's price must fall until its yield matches the market; when rates fall, existing bond prices rise",
    "description": "A seesaw has 'interest rate' on one end and 'bond price' on the other; an old bond pays 50 dollars a year on 1,000 dollars (5%); market rates rise to 10%, the rate end goes up and the price end goes down until the old bond sells for 500 dollars (50 ÷ 500 = 10%); then rates fall to 4% and the seesaw tips the other way to a price of 1,250 dollars.",
    "tags": ["bond prices", "interest rates", "inverse relationship", "bond yield", "fixed coupon", "financial assets", "stocks and bonds", "opportunity cost of holding money", "nominal interest rate", "bond market"],
    "aliases": ["why do bond prices fall when interest rates rise", "relationship between bond prices and interest rates", "how to find a bond's yield"],
    "example": "bond pays 50 dollars a year: 1,000 at 5%, 500 at 10%, 1,250 at 4%",
}


class EconBondPricesInterestRates(BoardScene):
    def construct(self):
        self.title("Bond prices vs interest rates")
        pivot = np.array([-2.6, -1.2, 0])
        fulcrum = Triangle(color=GREY_B, fill_opacity=1, fill_color=GREY_D).scale(0.45).move_to(pivot + DOWN * 0.35)
        L = 2.6
        ang = ValueTracker(0.0)

        def ends():
            a = ang.get_value()
            d = np.array([np.cos(a), np.sin(a), 0])
            return pivot - d * L, pivot + d * L
        beam = always_redraw(lambda: Line(*ends(), color=CHALK, stroke_width=8))
        lb = always_redraw(lambda: box("interest\nrate", C3, 24).move_to(ends()[0] + UP * 0.55))
        rb = always_redraw(lambda: box("bond\nprice", C1, 24).move_to(ends()[1] + UP * 0.55))
        self.play(FadeIn(fulcrum), Create(beam), FadeIn(lb), FadeIn(rb))
        p = side_panel(T("Old bond pays $50 a year", SMALL), T("price $1,000 → 50 ÷ 1,000 = 5%", SMALL, C1),
                       center_x=3.9, width=5.4)
        self.play(Write(p))
        self.caption("A bond's yearly payment is fixed.", wait=1.0)
        p2 = side_panel(T("Old bond pays $50 a year", SMALL), T("new bonds pay 10%", SMALL, C3),
                        T("old bond falls to $500", SMALL, C1), T("50 ÷ 500 = 10%", SMALL, HI), center_x=3.9, width=5.4)
        self.play(ReplacementTransform(p[0], p2[0]), FadeOut(p[1]), Write(p2[1]))
        self.play(ang.animate.set_value(-0.35), run_time=1.5)
        self.play(Write(p2[2:]))
        self.caption("Rates rise: nobody pays $1,000 for a 5% bond.", color=C3, wait=1.4)
        p3 = side_panel(T("Old bond pays $50 a year", SMALL), T("rates fall to 4%", SMALL, C3),
                        T("old bond rises to $1,250", SMALL, C1), T("50 ÷ 1,250 = 4%", SMALL, HI), center_x=3.9, width=5.4)
        self.play(ang.animate.set_value(0.35), ReplacementTransform(p2, p3), run_time=2)
        self.caption("Rates fall: the old bond's fixed $50 looks better.", color=C1, wait=1.4)
        self.caption("Interest rates and bond prices move oppositely.", color=HI, wait=1.4)
        self.ending("Which way did interest rates move in your problem?")
