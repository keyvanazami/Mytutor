import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "boxplot-five-number-summary",
    "title": "Five-number summary, boxplots and the 1.5 IQR outlier rule",
    "courses": ["AP Statistics"],
    "unit": "Stats 1: Exploring one-variable data",
    "ced_topics": ["1.7", "1.8"],
    "concept": "The five-number summary (min, Q1, median, Q3, max) draws a boxplot; IQR = Q3 − Q1 and any value beyond 1.5 IQR from the quartiles is an outlier",
    "description": "Fifteen sorted values on a dot plot: the median splits them, Q1 and Q3 split each half, the box and whiskers are drawn, the fences Q3 + 1.5·IQR = 22.5 is marked and the value 30 is flagged as an outlier.",
    "tags": ["boxplot", "box and whisker plot", "five-number summary", "quartiles", "Q1", "Q3", "IQR", "interquartile range", "outlier rule", "1.5 IQR", "fences"],
    "aliases": ["box plot", "how to find quartiles", "is it an outlier", "modified boxplot"],
    "example": "2, 4, 5, 5, 6, 7, 7, 8, 9, 10, 11, 12, 13, 14, 30",
}


class BoxplotFiveNumberSummary(BoardScene):
    def construct(self):
        self.title("Five-number summary and boxplots")
        data = [2, 4, 5, 5, 6, 7, 7, 8, 9, 10, 11, 12, 13, 14, 30]
        nl, nums = number_line(0, 32, 2, length=12, label_every=2)
        VGroup(nl, nums).shift(DOWN * 1.6)
        dots = dot_plot(nl, data)
        self.play(Create(nl), FadeIn(nums), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(d, scale=0.5) for d in dots], lag_ratio=0.06), run_time=1.4)
        self.caption("15 values, in order.", wait=0.8)

        y_box = 0.9
        def mark(v, label, color, top=0.75):
            p = nl.n2p(v)
            ln = DashedLine(p + UP * 0.15, [p[0], y_box + top, 0], color=color, stroke_width=2)
            t = T(label, SMALL, color).next_to(ln, UP, buff=0.08)
            return VGroup(ln, t)

        m = mark(8, "median 8", HI, top=1.25)
        self.play(dots[7].animate.set_color(HI), Create(m), run_time=0.9)
        self.caption("Median: the middle (8th) value.", wait=1)
        q1, q3 = mark(5, "Q1 = 5", C2), mark(12, "Q3 = 12", C2)
        self.play(dots[3].animate.set_color(C2), dots[11].animate.set_color(C2), Create(q1), Create(q3), run_time=1)
        self.caption("Q1 and Q3: the middles of each half.", wait=1.2)

        x = lambda v: nl.n2p(v)[0]
        box = Rectangle(width=x(12) - x(5), height=0.7, color=C2, stroke_width=4).move_to([(x(5) + x(12)) / 2, y_box, 0])
        midl = Line([x(8), y_box - 0.35, 0], [x(8), y_box + 0.35, 0], color=HI, stroke_width=5)
        lw = Line([x(2), y_box, 0], [x(5), y_box, 0], color=CHALK, stroke_width=3)
        rw = Line([x(12), y_box, 0], [x(14), y_box, 0], color=CHALK, stroke_width=3)
        self.play(Create(box), Create(midl), Create(lw), Create(rw), run_time=1.2)
        iqr = T("IQR = 12 − 5 = 7", MID, C2).move_to([0.6, 2.6, 0], aligned_edge=LEFT)
        self.play(Write(iqr))
        self.caption("The box holds the middle half of the data.", wait=1.2)

        fence = T("fence: 12 + 1.5 × 7 = 22.5", MID, C3).next_to(iqr, DOWN, aligned_edge=LEFT)
        fl = DashedLine(nl.n2p(22.5) + DOWN * 0.1, [x(22.5), y_box + 0.6, 0], color=C3, stroke_width=3)
        self.play(Write(fence), Create(fl), run_time=1)
        star = Star(5, outer_radius=0.16, color=C3, fill_opacity=1).move_to([x(30), y_box, 0])
        self.play(dots[14].animate.set_color(C3), FadeIn(star, scale=0.4), run_time=0.8)
        self.caption("30 is past the fence: an outlier, plotted on its own.", color=C3, wait=1.8)
        self.ending("Find Q1 and Q3 first, then check the fences.")
