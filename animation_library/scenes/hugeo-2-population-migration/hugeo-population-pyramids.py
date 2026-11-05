import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-population-pyramids",
    "title": "Reading population pyramids: expanding, stationary, contracting",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 2: Population and Migration Patterns and Processes",
    "ced_topics": ["2.3", "2.4"],
    "concept": "A population pyramid shows the share of males and females in each age group; a wide base means high birth rates and rapid growth, straight sides mean slow growth, and a narrow base with a wide top means low birth rates, an aging population and possible decline",
    "description": "Bars for males (left) and females (right) in 10-year age groups form a wide-based expanding pyramid (stage 2: many children, high birth rate, high youth dependency). The bars then morph into a column-shaped stationary pyramid (stage 4) and a contracting pyramid with a narrow base and wide middle and top (stage 5: few births, many elderly, high elderly dependency). A highlight on the base and on the 60+ bars shows where to look.",
    "tags": ["population pyramid", "age-sex structure", "population composition", "expanding pyramid", "contracting pyramid", "stationary pyramid", "dependency ratio", "aging population", "youth dependency", "demographic transition stages"],
    "aliases": ["how to read a population pyramid", "what does a wide base on a population pyramid mean", "which stage of the DTM is this pyramid"],
    "example": "illustrative shapes: expanding (stage 2), stationary (stage 4), contracting (stage 5)",
}


class HugeoPopulationPyramids(BoardScene):
    def construct(self):
        self.title("Population pyramids")
        ages = ["0-9", "10-19", "20-29", "30-39", "40-49", "50-59", "60-69", "70+"]
        shapes = {
            "expanding": [15, 12, 9, 6, 4, 2.6, 1.4, 0.6],
            "stationary": [6.4, 6.5, 6.6, 6.6, 6.4, 6.2, 5.8, 4.8],
            "contracting": [3.8, 4.4, 5.2, 6.2, 7.0, 7.6, 7.4, 7.8],
        }
        cx, base_y, bh, k = -1.6, -2.35, 0.55, 0.2

        def pyramid(vals, color_m=C1, color_f=C4):
            g = VGroup()
            for i, v in enumerate(vals):
                y = base_y + bh * (i + 0.5)
                m = Rectangle(width=v * k, height=bh - 0.06, stroke_width=0, fill_color=color_m, fill_opacity=0.8)
                f = Rectangle(width=v * k, height=bh - 0.06, stroke_width=0, fill_color=color_f, fill_opacity=0.8)
                m.move_to([cx - 0.45 - v * k / 2, y, 0])
                f.move_to([cx + 0.45 + v * k / 2, y, 0])
                g.add(VGroup(m, f))
            return g
        labels = VGroup(*[T(a, 20, GREY_A).move_to([cx, base_y + bh * (i + 0.5), 0]) for i, a in enumerate(ages)])
        heads = VGroup(T("male", SMALL, C1).move_to([cx - 2.0, 2.45, 0]), T("female", SMALL, C4).move_to([cx + 2.0, 2.45, 0]))
        self.play(FadeIn(labels), FadeIn(heads), run_time=0.6)
        pyr = pyramid(shapes["expanding"])
        self.play(LaggedStart(*[GrowFromCenter(b) for b in pyr], lag_ratio=0.1), run_time=1.4)
        name = T("expanding", MID, HI).move_to([4.5, 2.2, 0])
        info = VGroup(T("wide base:", SMALL, HI), T("high birth rate", SMALL), T("rapid growth", SMALL),
                      T("DTM stage 2", SMALL, C2)).arrange(DOWN, aligned_edge=LEFT, buff=0.15).next_to(name, DOWN, buff=0.35)
        self.play(FadeIn(name), FadeIn(info))
        base_box = SurroundingRectangle(VGroup(*pyr[:2]), color=HI, buff=0.08)
        self.play(Create(base_box))
        self.caption("Each bar: share of people in that age group.", wait=0.6)
        self.caption("A wide base means many children: fast growth.", color=HI, wait=1.0)
        self.play(FadeOut(base_box))

        new = pyramid(shapes["stationary"])
        name2 = T("stationary", MID, HI).move_to(name)
        info2 = VGroup(T("straight sides:", SMALL, HI), T("low births and deaths", SMALL), T("slow growth", SMALL),
                       T("DTM stage 4", SMALL, C2)).arrange(DOWN, aligned_edge=LEFT, buff=0.15).next_to(name, DOWN, buff=0.35)
        self.play(Transform(pyr, new), ReplacementTransform(name, name2), ReplacementTransform(info, info2), run_time=1.5)
        self.caption("Straight sides: births about equal deaths.", wait=1.0)

        new2 = pyramid(shapes["contracting"])
        name3 = T("contracting", MID, HI).move_to(name)
        info3 = VGroup(T("narrow base:", SMALL, HI), T("few births, many elderly", SMALL), T("possible decline", SMALL),
                       T("DTM stage 5", SMALL, C2)).arrange(DOWN, aligned_edge=LEFT, buff=0.15).next_to(name, DOWN, buff=0.35)
        self.play(Transform(pyr, new2), ReplacementTransform(name2, name3), ReplacementTransform(info2, info3), run_time=1.5)
        old_box = SurroundingRectangle(VGroup(*pyr[6:]), color=C3, buff=0.08)
        self.play(Create(old_box))
        self.caption("Narrow base, wide top: an aging population.", color=C3, wait=1.0)
        self.caption("More elderly per worker: high dependency.", color=C3, wait=1.0)
        self.ending("Where is the widest part of your pyramid?")
