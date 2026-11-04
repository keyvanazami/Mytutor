import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "z-scores",
    "title": "z-scores: how many standard deviations from the mean",
    "courses": ["AP Statistics"],
    "unit": "Stats 1: Exploring one-variable data",
    "ced_topics": ["1.7", "1.10"],
    "concept": "A z-score (value − mean) / SD says how many standard deviations a value is from the mean, so values from different distributions can be compared",
    "description": "A math score of 85 (mean 75, SD 5) and an English score of 90 (mean 82, SD 8) are placed on their own bell curves; z = 2 versus z = 1 shows the math score is the more unusual one.",
    "tags": ["z-score", "standardized score", "standardize", "standard deviations from the mean", "compare scores", "relative standing", "z = (x − mean)/SD"],
    "aliases": ["z score formula", "which score is better relatively", "standardizing a value"],
    "example": "math 85 (mean 75, SD 5) vs English 90 (mean 82, SD 8)",
}


class ZScores(BoardScene):
    def construct(self):
        self.title("z-scores")
        f = row(T("z =", MID), frac("value − mean", "SD", MID)).move_to([0, 2.3, 0])
        self.play(Write(f))
        self.caption("How many SDs is it from the mean?", wait=1)

        def panel(mu, sd, x, name, col, y):
            ax, labs = normal_axes(mu, sd, x_len=7.2, y_len=1.5, size=18)
            curve = bell(ax, col, stroke_width=3)
            g = VGroup(ax, labs, curve).move_to([-2.4, y, 0])
            z = (x - mu) / sd
            p = ax.c2p(z, 0)
            pin = Line(p, ax.c2p(z, normal_pdf(z) + 0.12), color=C3, stroke_width=4)
            lab = T(f"{name} {x}", SMALL, col).move_to([3.0, y + 0.35, 0])
            zt = row(T("z =", SMALL), frac(f"{x} − {mu}", str(sd), SMALL), T(f"= {z:g}", SMALL, C3)).next_to(lab, DOWN, buff=0.15)
            if zt.get_right()[0] > 6.9:
                zt.shift(LEFT * (zt.get_right()[0] - 6.9))
            return g, pin, lab, zt

        g1, p1, l1, z1 = panel(75, 5, 85, "Math", C1, 0.55)
        g2, p2, l2, z2 = panel(82, 8, 90, "English", C2, -1.75)
        self.play(FadeIn(g1), Write(l1), run_time=1)
        self.play(Create(p1), Write(z1), run_time=1.2)
        self.caption("Math: 85 is 2 SDs above its mean.", wait=1.2)
        self.play(FadeIn(g2), Write(l2), run_time=1)
        self.play(Create(p2), Write(z2), run_time=1.2)
        self.caption("English: 90 is only 1 SD above its mean.", wait=1.2)
        self.play(Indicate(z1[-1], color=HI, scale_factor=1.4), run_time=1)
        self.caption("Higher z = more unusual: the math score stands out more.", color=HI, wait=2)
        self.ending("Negative z means below the mean.")
