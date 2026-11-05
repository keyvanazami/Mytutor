import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-bid-rent-concentric-zones",
    "title": "Bid-rent theory and the Burgess concentric zone model",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 6: Cities and Urban Land-Use Patterns and Processes",
    "ced_topics": ["6.5", "6.6"],
    "concept": "Land is most accessible, and so most expensive, at the central business district; commercial users outbid others there, then industry, then housing, and land value and density fall with distance, which produces the rings of the Burgess concentric zone model",
    "description": "A bid-rent graph shows rent falling with distance from the CBD for retail/offices (steepest), industry and housing (flattest); the highest line in each stretch is highlighted. Then the five Burgess rings grow outward around the CBD: 1 central business district, 2 zone of transition (factories, older housing), 3 working-class homes, 4 middle-class residences, 5 commuter zone, with an arrow showing land value and density dropping outward.",
    "tags": ["bid-rent theory", "concentric zone model", "Burgess model", "central business district", "CBD", "zone of transition", "commuter zone", "land value", "urban density gradient", "urban models"],
    "aliases": ["what is bid rent theory", "what are the zones in the Burgess concentric zone model", "why are skyscrapers in the CBD"],
    "example": "rents: retail 10 − 5d, industry 6.5 − 1.5d, housing 4 − 0.6d; five Burgess rings",
}


class HugeoBidRentConcentricZones(BoardScene):
    def construct(self):
        self.title("Bid-rent and concentric zones")
        ax = Axes(x_range=[0, 7, 1], y_range=[0, 10, 2], x_length=4.8, y_length=4.2,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.16,
                               "include_ticks": False})
        ax.move_to([-4.1, -0.1, 0])
        yl = T("rent per m²", 22, GREY_A).next_to(ax.c2p(0, 10), RIGHT, buff=0.15)
        xl = T("distance from CBD", 22, GREY_A).next_to(ax.c2p(7, 0), DOWN, buff=0.15).shift(LEFT * 0.9)
        self.play(Create(ax), FadeIn(yl), FadeIn(xl), run_time=0.8)
        uses = [("retail, offices", 10, 5.0, C3), ("industry", 6.5, 1.5, GREY_A), ("housing", 4, 0.6, C2)]
        labs = VGroup()
        for name, a, b, col in uses:
            self.play(Create(Line(ax.c2p(0, a), ax.c2p(a / b, 0), color=col, stroke_width=3, stroke_opacity=0.6)), run_time=0.5)
            labs.add(T(name, 22, col))
        labs.arrange(DOWN, aligned_edge=LEFT, buff=0.1).move_to([-2.6, 1.7, 0])
        self.play(FadeIn(labs))
        c1 = 3.5 / 3.5          # retail = industry at d = 1
        c2 = 2.5 / 0.9          # industry = housing at d ≈ 2.78
        cuts = [0, c1, c2, 4 / 0.6]
        tops = VGroup(*[Line(ax.c2p(cuts[i], a - b * cuts[i]), ax.c2p(cuts[i + 1], a - b * cuts[i + 1]), color=col, stroke_width=7)
                        for i, (_, a, b, col) in enumerate(uses)])
        self.play(LaggedStart(*[Create(t) for t in tops], lag_ratio=0.5), run_time=1.4)
        self.caption("The highest bidder gets each location.", color=HI, wait=1.0)
        self.caption("Center land is most accessible, so most costly.", wait=0.8)

        center = np.array([4.0, -0.1, 0])
        zones = [("1 CBD", C3), ("2 transition", GREY_B), ("3 working class", C1), ("4 middle class", C2), ("5 commuter", C4)]
        rs = [0.5, 1.0, 1.5, 2.0, 2.5]
        rings = VGroup(*[Circle(radius=r, color=col, stroke_width=2).set_fill(col, 0.4).move_to(center).set_z_index(10 - i)
                         for i, ((_, col), r) in enumerate(zip(zones, rs))])
        for r in rings:
            self.play(GrowFromCenter(r), run_time=0.45)
        names = VGroup()
        for i, (n, col) in enumerate(zones):
            y = center[1] + (rs[i] + (rs[i - 1] if i else 0)) / 2
            t = T(n.split(" ")[0], 22, CHALK).move_to([center[0], y if i else center[1], 0]).set_z_index(20)
            names.add(t)
        key = VGroup(*[T(n, 22, col) for n, col in zones]).arrange(DOWN, aligned_edge=LEFT, buff=0.08)
        key.move_to([0.25, 0.2, 0])
        self.play(FadeIn(names), FadeIn(key))
        self.caption("Burgess: the city grows in rings from the CBD.", wait=1.2)
        arr = Arrow(center + RIGHT * 0.2, center + RIGHT * 2.6, buff=0, color=HI, stroke_width=5).set_z_index(25)
        al = VGroup(T("outward: land value", 22, HI), T("and density fall", 22, HI)).arrange(DOWN, aligned_edge=LEFT, buff=0.06).next_to(key, DOWN, buff=0.35)
        self.play(GrowArrow(arr), FadeIn(al))
        self.caption("Farther out: cheaper land, lower density.", color=HI, wait=1.2)
        self.ending("Which zone fits the land use in your question?")
