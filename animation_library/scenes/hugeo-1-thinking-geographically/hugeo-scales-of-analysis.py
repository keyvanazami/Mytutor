import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-scales-of-analysis",
    "title": "Scales of analysis: the same data shows different patterns",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 1: Thinking Geographically",
    "ced_topics": ["1.6"],
    "concept": "Patterns and processes look different at the global, national, regional and local scales; an average at one scale can hide large differences at a smaller scale, so geographers choose the scale that fits the question",
    "description": "A country is drawn as one square with one value: 50% of households have broadband. It splits into four regions (80%, 30%, 55%, 35%) that still average 50%, then the 80% region splits into four counties (95%, 90%, 75%, 60%) and the 30% region into counties (55%, 30%, 20%, 15%). Colours get lighter as the value rises, so a uniform national pattern becomes a clear regional and local pattern.",
    "tags": ["scale of analysis", "global national regional local", "map scale vs scale of analysis", "aggregation", "spatial patterns", "data at different scales", "regional variation", "thinking geographically", "averages hide variation", "zoom in"],
    "aliases": ["what is scale of analysis", "why does changing scale change the pattern", "national vs local scale example"],
    "example": "broadband access: country 50%; regions 80, 30, 55, 35%; counties 95, 90, 75, 60% and 55, 30, 20, 15%",
}


def shade(v):
    return interpolate_color(ManimColor("#2f5a45"), ManimColor(BLUE_A), v / 100)


class HugeoScalesOfAnalysis(BoardScene):
    def construct(self):
        self.title("Scales of analysis")
        size = 4.6
        center = np.array([-2.2, -0.05, 0])

        def cell(c, s, v, fs):
            sq = Square(side_length=s, stroke_color=CHALK, stroke_width=3, fill_color=shade(v), fill_opacity=0.9).move_to(c)
            return VGroup(sq, T(f"{v}%", fs, BLACK if v > 60 else CHALK).move_to(c))
        nat = cell(center, size, 50, BIG)
        lab = T("national scale", SMALL, HI).move_to([3.9, 2.3, 0])
        self.play(FadeIn(nat), FadeIn(lab))
        self.caption("Country: 50% of homes have broadband.", wait=1.0)
        h = size / 2
        offs = [UL, UR, DL, DR]
        vals = [80, 30, 55, 35]
        regs = VGroup(*[cell(center + o * h / 2, h, v, MID) for o, v in zip(offs, vals)])
        lab2 = T("regional scale", SMALL, HI).move_to(lab)
        self.play(FadeOut(nat), FadeIn(regs), ReplacementTransform(lab, lab2), run_time=1.2)
        avg = T("(80 + 30 + 55 + 35) ÷ 4 = 50", SMALL, GREY_A).move_to([3.9, 1.5, 0])
        self.play(FadeIn(avg))
        self.caption("Regions differ a lot, yet still average 50%.", wait=1.2)
        q = h / 2
        c80 = [95, 90, 75, 60]
        c30 = [55, 30, 20, 15]
        k80 = VGroup(*[cell(regs[0][0].get_center() + o * q / 2, q, v, 24) for o, v in zip(offs, c80)])
        k30 = VGroup(*[cell(regs[1][0].get_center() + o * q / 2, q, v, 24) for o, v in zip(offs, c30)])
        lab3 = T("local scale", SMALL, HI).move_to(lab)
        self.play(FadeOut(regs[0]), FadeOut(regs[1]), FadeIn(k80), FadeIn(k30), ReplacementTransform(lab2, lab3),
                  run_time=1.2)
        self.caption("Zoom in again: counties vary even more.", wait=1.0)
        notes = VGroup(T("national: looks even", 24, CHALK), T("regional: west vs east", 24, CHALK),
                       T("local: gaps inside regions", 24, CHALK)).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        notes.move_to([3.9, -0.3, 0])
        self.play(LaggedStart(*[FadeIn(n) for n in notes], lag_ratio=0.3), run_time=1.2)
        self.caption("Same data, different pattern at each scale.", color=HI, wait=1.4)
        self.ending("At what scale is the data in your question?")
