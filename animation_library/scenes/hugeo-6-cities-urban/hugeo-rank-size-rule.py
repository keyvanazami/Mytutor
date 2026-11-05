import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-rank-size-rule",
    "title": "The rank-size rule vs the primate city",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 6: Cities and Urban Land-Use Patterns and Processes",
    "ced_topics": ["6.4"],
    "concept": "Under the rank-size rule the nth-largest city has about 1/n the population of the largest city, giving an evenly spread urban hierarchy; a primate city is more than twice as large as the next city and dominates the country's economy, politics and culture",
    "description": "Bars for a country's six largest cities follow the rank-size rule: 12 million, then 12/2 = 6, 12/3 = 4, 12/4 = 3, 12/5 = 2.4 and 12/6 = 2 million, with the 1/n fractions written under each bar. The bars then morph into a primate-city pattern: 12 million, then only 2, 1.6, 1.2, 1 and 0.8 million, so the first city is 6 times the second and is highlighted as the primate city.",
    "tags": ["rank-size rule", "primate city", "law of the primate city", "urban hierarchy", "city size distribution", "Mark Jefferson", "Zipf's law", "megacity", "central place theory", "urban systems"],
    "aliases": ["what is the rank size rule", "what is a primate city", "how to tell if a country has a primate city"],
    "example": "rank-size: 12, 6, 4, 3, 2.4, 2 million; primate: 12, 2, 1.6, 1.2, 1, 0.8 million",
}


class HugeoRankSizeRule(BoardScene):
    def construct(self):
        self.title("Rank-size rule vs primate city")
        ax = Axes(x_range=[0, 6.5, 1], y_range=[0, 13, 2], x_length=7.6, y_length=4.4,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": False, "include_ticks": False})
        ax.move_to([-2.2, -0.1, 0])
        yl = T("population (millions)", 22, GREY_A).next_to(ax.c2p(0, 13), UP, buff=0.1).shift(RIGHT * 1.0)
        ticks = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(0, v), LEFT, buff=0.1) for v in (2, 4, 6, 8, 10, 12)])
        ranks = VGroup(*[T(f"#{k}", 22, GREY_A).next_to(ax.c2p(k - 0.5, 0), DOWN, buff=0.12) for k in range(1, 7)])
        self.play(Create(ax), FadeIn(yl), FadeIn(ticks), FadeIn(ranks), run_time=0.8)

        def bars(vals, color):
            g = VGroup()
            for k, v in enumerate(vals, start=1):
                p0, p1 = ax.c2p(k - 0.85, 0), ax.c2p(k - 0.15, v)
                r = Rectangle(width=p1[0] - p0[0], height=p1[1] - p0[1], stroke_width=0, fill_color=color, fill_opacity=0.8)
                r.move_to([(p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, 0])
                g.add(r)
            return g

        def vlabels(vals, bars_, color):
            return VGroup(*[T(f"{v:g}", 22, color).next_to(b, UP, buff=0.06) for v, b in zip(vals, bars_)])
        rs = [12, 6, 4, 3, 2.4, 2]
        b1 = bars(rs, C1)
        l1 = vlabels(rs, b1, C1)
        self.play(GrowFromEdge(b1[0], DOWN), FadeIn(l1[0]), run_time=0.6)
        self.caption("Largest city: 12 million.", wait=0.4)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in b1[1:]], lag_ratio=0.2),
                  LaggedStart(*[FadeIn(l) for l in l1[1:]], lag_ratio=0.2), run_time=1.6)
        rule = side_panel(T("rank-size rule", MID, C1), T("city #n ≈ largest ÷ n", SMALL),
                          T("12 ÷ 2 = 6", SMALL), T("12 ÷ 3 = 4", SMALL), T("12 ÷ 4 = 3", SMALL),
                          center_x=4.6, width=3.8, top=2.5, buff=0.25)
        self.play(FadeIn(rule), run_time=0.8)
        self.caption("City #n has about 1/n of the largest.", color=C1, wait=1.2)
        self.caption("An even urban hierarchy (e.g. the United States).", wait=1.0)

        ps = [12, 2, 1.6, 1.2, 1, 0.8]
        b2 = bars(ps, C3)
        l2 = vlabels(ps, b2, C3)
        rule2 = side_panel(T("primate city", MID, C3), T("#1 more than twice #2", SMALL),
                           T("12 ÷ 2 = 6 times bigger", SMALL), T("dominates economy,", SMALL), T("government, culture", SMALL),
                           center_x=4.6, width=3.8, top=2.5, buff=0.25)
        self.play(Transform(b1, b2), Transform(l1, l2), ReplacementTransform(rule, rule2), run_time=1.6)
        self.play(Indicate(b1[0], color=HI))
        self.caption("Primate city: one giant, then much smaller cities.", color=C3, wait=1.2)
        self.ending("Is your country's #1 city more than twice #2?")
