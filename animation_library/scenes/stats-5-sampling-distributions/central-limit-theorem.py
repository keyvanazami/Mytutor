import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "central-limit-theorem",
    "title": "Sampling distribution of the sample mean and the central limit theorem",
    "courses": ["AP Statistics"],
    "unit": "Stats 5: Sampling distributions",
    "ced_topics": ["5.3", "5.7"],
    "concept": "The sampling distribution of x̄ is centered at μ with SD σ/√n, and by the central limit theorem it is approximately normal for large n (n ≥ 30) even when the population is skewed",
    "description": "A strongly right-skewed population (mean 4, SD 4) is shown, then histograms of 2000 sample means for n = 2, 5 and 30 morph from skewed to bell-shaped while narrowing; the SD σ/√n shrinks to 0.73 for n = 30.",
    "tags": ["central limit theorem", "CLT", "sampling distribution", "sample mean", "x-bar", "standard error", "sigma over root n", "n ≥ 30", "approximately normal", "sampling variability"],
    "aliases": ["why is the sampling distribution normal", "standard deviation of the sample mean", "what does the CLT say"],
    "example": "skewed population mean 4 SD 4, samples of n = 2, 5, 30",
}


class CentralLimitTheorem(BoardScene):
    def construct(self):
        self.title("The central limit theorem")
        rng = np.random.default_rng(2)
        ax, nums = board_axes((0, 16, 2), (0, 1, 0.25), x_len=7.4, y_len=4.2, x_label="x", y_label="", numbers=True, size=18)
        VGroup(ax, nums).shift(LEFT * 2.6 + DOWN * 0.5)
        for m in list(nums):
            if m.get_center()[0] < ax.c2p(0, 0)[0] - 0.05:
                nums.remove(m)

        def hist(sample, color):
            w = 0.5
            counts, edges = np.histogram(sample, bins=np.arange(0, 16 + w, w))
            dens = counts / (len(sample) * w)
            scale = 0.9 / max(dens.max(), 1e-9)
            return hist_bars(ax, edges[:-1], dens * scale, w, color=color)

        pop = rng.exponential(4, 20000)
        cur = hist(pop, C3)
        self.play(Create(ax), FadeIn(nums), FadeIn(cur), run_time=1.3)
        info = side_panel(T("population", MID, C3), T("μ = 4, σ = 4", SMALL), T("strongly skewed right", SMALL), center_x=4.3, width=4.8)
        self.play(Write(info))
        self.caption("A skewed population (heights rescaled to fit).", wait=1.3)
        for n, col in ((2, C1), (5, C1), (30, C2)):
            means = rng.exponential(4, (2000, n)).mean(axis=1)
            new = hist(means, col)
            new_info = side_panel(T(f"means of n = {n}", MID, col), T("center: μ = 4", SMALL),
                                  T(f"SD = 4/√{n} ≈ {4 / np.sqrt(n):.2f}", SMALL), center_x=4.3, width=4.8)
            self.play(ReplacementTransform(cur, new), ReplacementTransform(info, new_info), run_time=1.5)
            cur, info = new, new_info
            self.caption({2: "Averages of 2: still skewed, a bit narrower.",
                          5: "Averages of 5: less skewed.",
                          30: "Averages of 30: close to normal, and narrow."}[n], wait=1.4)
        curve = ax.plot(lambda x: 0.9 * np.exp(-((x - 4) / 0.73) ** 2 / 2), x_range=[1, 7], color=HI, stroke_width=4)
        self.play(Create(curve))
        self.caption("Large n: x̄ is approximately normal, whatever the population.", color=HI, wait=2)
        self.ending("Check n ≥ 30 (or a normal population) before using normal.")
