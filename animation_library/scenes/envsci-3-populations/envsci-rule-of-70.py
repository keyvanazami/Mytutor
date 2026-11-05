import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-rule-of-70",
    "title": "Doubling time and the rule of 70",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 3: Populations",
    "ced_topics": ["3.8"],
    "concept": "A population growing at a constant percent per year grows exponentially; its doubling time is about 70 divided by the percent growth rate",
    "description": "A population of 100 million growing 2% a year is plotted: dashed guides show it reaching 200 million at 35 years and 400 million at 70 years, because 70 ÷ 2 = 35. The growth rate comes from (birth rate − death rate) ÷ 10 = (30 − 10) ÷ 10 = 2%. A second curve at 1% takes 70 years to double once.",
    "tags": ["rule of 70", "doubling time", "exponential growth", "population growth rate", "percent growth", "J-curve", "birth rate minus death rate", "per 1000 to percent", "human population growth", "APES math"],
    "aliases": ["how to calculate doubling time", "what is the rule of 70", "how long until the population doubles"],
    "example": "2% per year: 70 ÷ 2 = 35 years; 100 → 200 → 400 million; CBR 30, CDR 10",
}


class EnvsciRuleOf70(BoardScene):
    def construct(self):
        self.title("Doubling time: the rule of 70")
        ax, ex = board_axes((0, 70, 35), (0, 400, 100), x_len=6.2, y_len=4.4, x_label="years", y_label="", size=20)
        VGroup(ax, ex).move_to([-2.9, -0.05, 0])
        yl = T("millions", 22, GREY_A).next_to(ax.c2p(0, 400), UP, buff=0.15)
        self.play(Create(ax), FadeIn(ex), FadeIn(yl), run_time=1)
        f2 = lambda t: 100 * 1.02 ** t
        f1 = lambda t: 100 * 1.01 ** t
        c2 = ax.plot(f2, x_range=[0, 70], color=C3, stroke_width=5)
        self.play(Create(c2), run_time=2)
        self.caption("100 million people growing 2% per year.", color=C3, wait=0.5)

        panel = side_panel(T("doubling time ≈ 70 ÷ r", MID, HI), T("70 ÷ 2 = 35 years", MID, C3), center_x=3.9, width=5.4, top=2.5)
        self.play(Write(panel[0]), run_time=0.8)
        self.play(Write(panel[1]), run_time=0.8)
        d1 = dashed_to_axes(ax, 35, f2(35), color=C3)
        d2 = dashed_to_axes(ax, 70, f2(70), color=C3)
        l1 = T("200", 22, C3).next_to(ax.c2p(35, f2(35)), UL, buff=0.08)
        l2 = T("400", 22, C3).next_to(ax.c2p(70, f2(70)), LEFT, buff=0.15)
        self.play(Create(d1), FadeIn(l1), run_time=0.8)
        self.caption("35 years later it has doubled to 200 million.", wait=0.4)
        self.play(Create(d2), FadeIn(l2), run_time=0.8)
        self.caption("35 more: doubled again, 400 million.", color=C3, wait=0.6)

        c1 = ax.plot(f1, x_range=[0, 70], color=C1, stroke_width=5)
        p1 = T("at 1%: 70 ÷ 1 = 70 years", SMALL, C1)
        rate = VGroup(T("growth rate r (%) =", SMALL, CHALK), T("(CBR − CDR) ÷ 10", SMALL, CHALK),
                      T("(30 − 10) ÷ 10 = 2%", SMALL, C2)).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        panel2 = side_panel(*[m.copy() for m in panel], p1, rate, center_x=3.9, width=5.4, top=2.5)
        self.play(Create(c1), FadeIn(panel2[2]), run_time=1.2)
        self.caption("Half the rate means twice the doubling time.", color=C1, wait=0.6)
        self.play(FadeIn(panel2[3]), run_time=0.8)
        self.caption("Rates per 1000 → percent: divide by 10.", color=C2, wait=1.6)
        self.ending("What percent growth rate does your problem give?")
