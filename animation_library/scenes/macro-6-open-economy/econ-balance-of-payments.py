import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-balance-of-payments",
    "title": "Balance of payments: the current account and the financial account",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 6: Open Economy: International Trade and Finance",
    "ced_topics": ["6.1"],
    "concept": "The balance of payments records a country's transactions with the rest of the world; the current account (trade in goods and services, investment income, transfers) and the capital and financial account must sum to zero, so a current account deficit is matched by a financial account surplus as foreigners use the dollars they earned to buy domestic assets",
    "description": "The US buys 100 billion dollars of cars from Japan: a car moves to the US and dollars move to Japan, and the current account bar drops to −100; Japan then uses those dollars to buy US Treasury bonds: the bonds move to Japan, dollars flow back, and the financial account bar rises to +100; the two bars cancel to a balance of 0.",
    "tags": ["balance of payments", "current account", "financial account", "capital account", "trade deficit", "current account deficit", "foreign purchases of assets", "net exports", "BOP sums to zero", "international capital flows"],
    "aliases": ["why does the balance of payments equal zero", "what goes in the current account vs financial account", "current account deficit financial account surplus"],
    "example": "US imports 100 billion dollars of cars; Japan buys 100 billion of US bonds",
}


class EconBalanceOfPayments(BoardScene):
    def construct(self):
        self.title("Balance of payments")
        us = box("United States", C1, MID, width=3.2, height=1.1).move_to([-4.6, 1.6, 0])
        jp = box("Japan", C3, MID, width=3.2, height=1.1).move_to([0.6, 1.6, 0])
        self.play(FadeIn(us), FadeIn(jp))
        base = Line([2.4, -1.0, 0], [6.6, -1.0, 0], color=GREY_B, stroke_width=2)
        ca_l = T("current\naccount", 22, C4).move_to([3.5, -2.45, 0])
        fa_l = T("financial\naccount", 22, C2).move_to([5.5, -2.45, 0])
        self.play(Create(base), FadeIn(ca_l), FadeIn(fa_l))
        car = box("cars", C3, SMALL).move_to(jp.get_center() + DOWN * 1.3)
        cash = box("$100 billion", C2, SMALL).move_to(us.get_center() + DOWN * 1.3)
        self.play(FadeIn(car), FadeIn(cash))
        self.play(car.animate.move_to(us.get_center() + DOWN * 1.3 + RIGHT * 0.0).shift(DOWN * 1.0),
                  cash.animate.move_to(jp.get_center() + DOWN * 1.3).shift(DOWN * 1.0), run_time=1.6)
        ca = Rectangle(width=1.2, height=1.0, stroke_width=0, fill_color=C4, fill_opacity=0.75).move_to([3.5, -1.5, 0])
        ca_t = T("−100", SMALL, C4).next_to(ca, UP, buff=0.1).shift(UP * 1.0)
        self.play(GrowFromEdge(ca, UP), FadeIn(ca_t))
        self.caption("US imports cars: current account −100 billion.", color=C4, wait=1.2)
        bond = box("US bonds", C1, SMALL).move_to(us.get_center() + DOWN * 1.3)
        self.play(FadeIn(bond))
        self.caption("Japan uses those dollars to buy US assets.", wait=0.4)
        self.play(bond.animate.move_to(jp.get_center() + DOWN * 1.3), cash.animate.move_to(us.get_center() + DOWN * 1.3), run_time=1.6)
        fa = Rectangle(width=1.2, height=1.0, stroke_width=0, fill_color=C2, fill_opacity=0.75).move_to([5.5, -0.5, 0])
        fa_t = T("+100", SMALL, C2).next_to(fa, UP, buff=0.1)
        self.play(GrowFromEdge(fa, DOWN), FadeIn(fa_t))
        self.caption("Financial account +100 billion.", color=C2, wait=1.0)
        tot = T("−100 + 100 = 0", MID, HI).move_to([4.5, 1.6, 0])
        self.play(Write(tot))
        self.caption("The two accounts always balance to zero.", color=HI, wait=1.6)
        self.ending("Which account does the deal in your problem go in?")
