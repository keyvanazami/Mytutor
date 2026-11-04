import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mean-vs-median",
    "title": "Mean versus median: resistance and skew",
    "courses": ["AP Statistics"],
    "unit": "Stats 1: Exploring one-variable data",
    "ced_topics": ["1.7", "1.8"],
    "concept": "The median is resistant to extreme values but the mean is pulled toward the tail, so in a right-skewed distribution the mean is greater than the median",
    "description": "Eleven values on a dot plot have mean and median 6; one value is dragged from 9 out to 30, the mean marker slides to 7.9 while the median stays at 6, showing the mean follows the tail.",
    "tags": ["mean", "median", "resistant", "nonresistant", "skew", "mean vs median", "measures of center", "balance point", "outlier effect"],
    "aliases": ["which is bigger mean or median", "why is the median resistant", "effect of an outlier on the mean"],
    "example": "3, 4, 5, 5, 6, 6, 6, 7, 7, 8, 9 then 9 becomes 30",
}


class MeanVsMedian(BoardScene):
    def construct(self):
        self.title("Mean versus median")
        nl, nums = number_line(0, 32, 2, length=12, label_every=2)
        VGroup(nl, nums).shift(DOWN * 1.4)
        data = [3, 4, 5, 5, 6, 6, 6, 7, 7, 8, 9]
        dots = dot_plot(nl, data)
        self.play(Create(nl), FadeIn(nums), LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.05), run_time=1.4)

        def marker(v, color, below):
            tri = Triangle(color=color, fill_opacity=1).scale(0.14)
            if below:
                tri.rotate(PI)
            p = nl.n2p(v)
            return tri.move_to(p + (UP * 1.75 if not below else UP * 2.2))

        mean_v, med_v = 6.0, 6.0
        mean_m = marker(mean_v, HI, False)
        med_m = marker(med_v, C2, True)
        mean_t = T("mean 6", SMALL, HI).next_to(mean_m, RIGHT, buff=0.1)
        med_t = T("median 6", SMALL, C2).next_to(med_m, LEFT, buff=0.1)
        self.play(FadeIn(mean_m), FadeIn(med_m), Write(mean_t), Write(med_t))
        self.caption("Symmetric: mean and median agree.", wait=1.2)

        tracker = ValueTracker(9)
        last = dots[-1]
        last.add_updater(lambda d: d.move_to(nl.n2p(tracker.get_value()) + UP * 0.25))
        def mean_now():
            return (sum(data[:-1]) + tracker.get_value()) / len(data)
        mean_m.add_updater(lambda m: m.move_to(nl.n2p(mean_now()) + UP * 1.75))
        mean_t.add_updater(lambda t: t.next_to(mean_m, RIGHT, buff=0.1))
        self.caption("Drag one value far out to the right...", wait=0)
        self.play(last.animate.set_color(C3), run_time=0.3)
        self.play(tracker.animate.set_value(30), run_time=3, rate_func=smooth)
        last.clear_updaters(); mean_m.clear_updaters(); mean_t.clear_updaters()
        new_t = T("mean 7.9", SMALL, HI).next_to(mean_m, RIGHT, buff=0.1)
        self.play(ReplacementTransform(mean_t, new_t))
        self.caption("The mean chases the tail; the median does not move.", wait=1.8)

        side = side_panel(T("skewed right: mean > median", MID, HI),
                          T("skewed left: mean < median", MID, C1),
                          T("median is resistant", MID, C2), center_x=3.6, top=2.6, width=6)
        self.play(Write(side), run_time=1.5)
        self.ending("Skewed or outliers? Report the median.")
