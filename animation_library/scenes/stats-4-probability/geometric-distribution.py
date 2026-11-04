import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "geometric-distribution",
    "title": "The geometric distribution: waiting for the first success",
    "courses": ["AP Statistics"],
    "unit": "Stats 4: Probability, random variables and probability distributions",
    "ced_topics": ["4.12"],
    "concept": "A geometric random variable counts trials until the first success; P(X = k) = (1 − p)^(k − 1) p, the bars always decrease, and the mean number of trials is 1/p",
    "description": "Each cereal box has a 20% chance of a prize: the path fail, fail, win gives 0.8 × 0.8 × 0.2 = 0.128 for the 3rd box, the shrinking bars for k = 1 to 12 are drawn, the mean 1/p = 5 boxes is marked, and P(X > 3) = 0.8³ is shown as 'first three all fail'.",
    "tags": ["geometric distribution", "geometric probability", "first success", "trials until success", "geompdf", "geomcdf", "mean 1/p", "waiting time", "at least one success"],
    "aliases": ["how many tries until", "probability first success on the kth trial", "geometric vs binomial"],
    "example": "20% chance of a prize per box, P(X = 3)",
}


class GeometricDistribution(BoardScene):
    def construct(self):
        self.title("The geometric distribution")
        boxes = VGroup()
        for i, (mark, col) in enumerate((("✗", C3), ("✗", C3), ("★", HI))):
            b = Square(0.9, color=GREY_B)
            boxes.add(VGroup(b, T(mark, BIG, col).move_to(b)))
        boxes.arrange(RIGHT, buff=0.35).move_to([-3.4, 2.0, 0])
        self.play(LaggedStart(*[FadeIn(b, shift=DOWN * 0.3) for b in boxes], lag_ratio=0.4), run_time=1.5)
        p3 = T("P(X = 3) = 0.8 × 0.8 × 0.2 = 0.128", MID, HI).move_to([3.0, 2.0, 0])
        if p3.get_right()[0] > 6.9:
            p3.shift(LEFT * (p3.get_right()[0] - 6.9))
        self.play(Write(p3))
        self.caption("20% chance per box: first prize in box 3 means two misses then a win.", wait=1.6)

        ax, nums = board_axes((0, 13, 1), (0, 0.25, 0.05), x_len=7.4, y_len=3.2, x_label="box", y_label="P", size=18)
        VGroup(ax, nums).move_to([-2.6, -1.3, 0])
        ps = [0.8 ** (k - 1) * 0.2 for k in range(1, 13)]
        bars = VGroup(*[hist_bars(ax, [k - 0.4], [p], 0.8, color=HI if k == 3 else C1)[0] for k, p in zip(range(1, 13), ps)])
        self.play(Create(ax), FadeIn(nums), run_time=0.8)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.08), run_time=1.6)
        self.caption("Each bar is 0.8 times the one before: always shrinking.", wait=1.3)
        mean = Triangle(color=C2, fill_opacity=1).scale(0.15).move_to(ax.c2p(5, 0) + DOWN * 0.42)
        mt = side_panel(T("mean = 1/p = 5 boxes", MID, C2), T("P(X > 3) = 0.8³ ≈ 0.51", MID, C3), center_x=4.3, width=4.8, top=0.6)
        self.play(FadeIn(mean), Write(mt[0]))
        self.caption("On average you wait 1/p = 5 boxes.", wait=1.3)
        self.play(Write(mt[1]), *[b.animate.set_fill(C3, 0.8) for b in bars[3:]])
        self.caption("More than 3 boxes = the first three all miss.", color=HI, wait=2)
        self.ending("Counting until the first success? It's geometric.")
