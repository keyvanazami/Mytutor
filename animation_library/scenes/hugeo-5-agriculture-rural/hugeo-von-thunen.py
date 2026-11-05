import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-von-thunen",
    "title": "The von Thünen model: bid-rent and agricultural rings",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 5: Agriculture and Rural Land-Use Patterns and Processes",
    "ced_topics": ["5.8"],
    "concept": "In von Thünen's model, each farm product can pay a different land rent depending on transport cost to the central market; land goes to whichever use pays the most at that distance, so perishable, bulky or intensive products sit close to the city and extensive land uses such as ranching sit farther out",
    "description": "A bid-rent graph plots rent against distance from the market town for four uses: market gardening and dairy (steepest, rent 10 dropping to 0 at 2.5), forest/wood (7.5 to 0 at 3.75), grains and field crops (5 to 0 at 5) and livestock ranching (flattest, 3 to 0 at 7.5). The highest line in each stretch is highlighted, and those stretches sweep around the town as four concentric rings: dairy out to 1.25, forest to 2.5, grains to 3.33, ranching to 7.5.",
    "tags": ["von Thunen model", "bid-rent", "agricultural land use", "concentric rings", "market gardening dairy", "transportation cost", "intensive vs extensive agriculture", "isolated state", "ranching", "rural land use"],
    "aliases": ["why is dairy farming closest to the city in von Thunen", "how does the von Thunen model work", "von Thunen rings order"],
    "example": "rents: dairy 10 − 4d, forest 7.5 − 2d, grain 5 − d, ranching 3 − 0.4d",
}


class HugeoVonThunen(BoardScene):
    def construct(self):
        self.title("The von Thünen model")
        ax = Axes(x_range=[0, 8, 1], y_range=[0, 10, 2], x_length=6.0, y_length=4.4,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.16,
                               "include_ticks": False})
        ax.move_to([-3.3, -0.2, 0])
        yl = T("land rent", 22, GREY_A).next_to(ax.c2p(0, 10), RIGHT, buff=0.15)
        xl = T("distance from market", 22, GREY_A).next_to(ax.c2p(8, 0), DOWN, buff=0.15).shift(LEFT * 1.2)
        self.play(Create(ax), FadeIn(yl), FadeIn(xl), run_time=0.8)
        uses = [("dairy, vegetables", 10, 4.0, C3), ("forest (wood)", 7.5, 2.0, C2), ("grains", 5, 1.0, HI),
                ("ranching", 3, 0.4, C4)]
        lines = VGroup()
        labs = VGroup()
        for name, a, b, col in uses:
            ln = Line(ax.c2p(0, a), ax.c2p(a / b, 0), color=col, stroke_width=3, stroke_opacity=0.6)
            lines.add(ln)
            labs.add(T(name, 22, col))
        labs.arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to([-1.75, 1.7, 0])
        for ln, lb in zip(lines, labs):
            self.play(Create(ln), FadeIn(lb), run_time=0.6)
        self.caption("Each use can pay a different rent at each distance.", wait=1.0)
        cuts = [0, 1.25, 2.5, 10 / 3, 7.5]
        tops = VGroup()
        for i, (name, a, b, col) in enumerate(uses):
            tops.add(Line(ax.c2p(cuts[i], a - b * cuts[i]), ax.c2p(cuts[i + 1], a - b * cuts[i + 1]), color=col, stroke_width=7))
        self.play(LaggedStart(*[Create(t) for t in tops], lag_ratio=0.5), run_time=1.6)
        self.caption("Land goes to whoever pays the most there.", color=HI, wait=0.8)

        center = np.array([3.9, -0.15, 0])
        k = 2.5 / 7.5
        rings = VGroup()
        for i in reversed(range(4)):
            col = uses[i][3]
            rings.add(Circle(radius=cuts[i + 1] * k, color=col, stroke_width=2).set_fill(col, 0.55).move_to(center).set_z_index(10 - i))
        town = VGroup(Dot(center, radius=0.12, color=CHALK), T("market", 22, CHALK).next_to(center, UP, buff=0.08)).set_z_index(20)
        drops = VGroup(*[DashedLine(ax.c2p(x, 0), ax.c2p(x, 9.5), color=GREY_B, stroke_width=1.5) for x in cuts[1:4]])
        self.play(Create(drops), run_time=0.6)
        for r in reversed(rings):
            self.play(GrowFromCenter(r), run_time=0.6)
        self.play(FadeIn(town))
        self.caption("Spin the graph around the town: rings appear.", wait=1.2)
        self.caption("Perishable, heavy goods stay close; ranching far.", wait=1.4)
        self.ending("Which ring does the product in your question fit?")
