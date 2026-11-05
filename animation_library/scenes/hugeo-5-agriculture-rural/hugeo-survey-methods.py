import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-survey-methods",
    "title": "Rural survey methods: metes and bounds, township and range, long lots",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 5: Agriculture and Rural Land-Use Patterns and Processes",
    "ced_topics": ["5.2"],
    "concept": "The way land was surveyed leaves lasting patterns on the rural landscape: metes and bounds uses natural features and gives irregular plots, township and range uses a rectangular grid of square-mile sections, and long lots divide land into narrow strips that each touch a river or road",
    "description": "Three panels are drawn one at a time. Metes and bounds: irregular plot lines follow a stream, a large tree and a stone wall (colonial eastern US). Township and range: a 6-by-6 grid of one-square-mile sections is laid down over flat land, with roads on the section lines (US Land Ordinance of 1785, Midwest). Long lots: thin strips run back from a river so each farm has river frontage (French settlement in Quebec and Louisiana).",
    "tags": ["survey methods", "metes and bounds", "township and range", "long lot", "rural settlement patterns", "Land Ordinance of 1785", "cultural landscape", "French long lots", "section grid", "rural land use"],
    "aliases": ["difference between metes and bounds and township and range", "what is a long lot system", "how was land divided in the US"],
    "example": "metes and bounds (eastern US), township and range (Midwest), long lots (Quebec, Louisiana)",
}


class HugeoSurveyMethods(BoardScene):
    def construct(self):
        self.title("Rural survey methods")
        xs = [-4.4, 0, 4.4]
        W, H = 4.0, 3.9
        frames = VGroup(*[Square(side_length=W, color=GREY_D, stroke_width=2).stretch_to_fit_height(H).move_to([x, 0.15, 0])
                          for x in xs])
        names = [("metes and bounds", C3), ("township and range", C1), ("long lots", C2)]
        heads = VGroup(*[T(n, SMALL, c).next_to(f, UP, buff=0.12) for (n, c), f in zip(names, frames)])
        self.play(Create(frames), run_time=0.8)
        # metes and bounds
        cx = xs[0]
        stream = VMobject(color=C1, stroke_width=4).set_points_smoothly(
            [[cx - 2.0, 1.5, 0], [cx - 1.0, 0.9, 0], [cx - 0.2, 1.2, 0], [cx + 0.7, 0.4, 0], [cx + 2.0, 0.6, 0]])
        tree = VGroup(Circle(radius=0.22, color=C2).set_fill(C2, 0.7), Line(ORIGIN, DOWN * 0.25, color=C2)).arrange(DOWN, buff=0)
        tree.move_to([cx - 0.6, -0.6, 0])
        stone = DashedLine([cx + 0.5, -1.7, 0], [cx + 1.6, -0.3, 0], color=GREY_A, stroke_width=4)
        self.play(FadeIn(heads[0]), Create(stream), FadeIn(tree), Create(stone), run_time=1)
        plots = VGroup(
            Polygon([cx - 2.0, 1.5, 0], [cx - 1.0, 0.9, 0], [cx - 0.6, -0.6, 0], [cx - 2.0, -0.9, 0], color=C3),
            Polygon([cx - 1.0, 0.9, 0], [cx - 0.2, 1.2, 0], [cx + 0.7, 0.4, 0], [cx + 1.6, -0.3, 0], [cx - 0.6, -0.6, 0], color=C3),
            Polygon([cx - 0.6, -0.6, 0], [cx + 0.5, -1.7, 0], [cx - 2.0, -1.8, 0], [cx - 2.0, -0.9, 0], color=C3),
        )
        for p in plots:
            p.set_stroke(C3, 3).set_fill(C3, 0.12)
        self.play(LaggedStart(*[Create(p) for p in plots], lag_ratio=0.3), run_time=1.4)
        self.caption("Metes and bounds: lines follow streams, trees, walls.", color=C3, wait=1.0)
        # township and range
        cx = xs[1]
        grid = VGroup()
        step = 3.6 / 6
        for i in range(7):
            grid.add(Line([cx - 1.8 + i * step, 0.15 - 1.8, 0], [cx - 1.8 + i * step, 0.15 + 1.8, 0], color=C1, stroke_width=3))
            grid.add(Line([cx - 1.8, 0.15 - 1.8 + i * step, 0], [cx + 1.8, 0.15 - 1.8 + i * step, 0], color=C1, stroke_width=3))
        self.play(FadeIn(heads[1]), LaggedStart(*[Create(g) for g in grid], lag_ratio=0.08), run_time=1.4)
        sec = Square(side_length=step, color=HI, stroke_width=4).set_fill(HI, 0.3).move_to([cx - 1.8 + 2.5 * step, 0.15 + 1.8 - 1.5 * step, 0])
        sl = T("1 square mile", 22, HI).next_to(frames[1], DOWN, buff=0.12)
        self.play(FadeIn(sec), FadeIn(sl))
        self.caption("Township and range: a grid of square-mile sections.", color=C1, wait=1.0)
        # long lots
        cx = xs[2]
        river = VMobject(color=C1, stroke_width=6).set_points_smoothly(
            [[cx - 2.0, -1.4, 0], [cx - 0.8, -1.25, 0], [cx + 0.6, -1.5, 0], [cx + 2.0, -1.35, 0]])
        rl = T("river", 22, C1).next_to(frames[2], DOWN, buff=0.12)
        self.play(FadeIn(heads[2]), Create(river), FadeIn(rl), run_time=0.8)
        strips = VGroup()
        n = 9
        for i in range(n):
            x0 = cx - 2.0 + i * 4.0 / n
            strips.add(Line([x0, -1.38, 0], [x0 + 0.25, 2.1, 0], color=C2, stroke_width=3))
        self.play(LaggedStart(*[Create(s) for s in strips], lag_ratio=0.1), run_time=1.2)
        self.caption("Long lots: thin strips, each touching the river.", color=C2, wait=1.0)
        self.caption("Survey methods still shape roads and fields today.", wait=1.2)
        self.ending("Which survey pattern matches the map in your question?")
