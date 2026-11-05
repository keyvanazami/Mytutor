import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-population-growth",
    "title": "Exponential vs logistic population growth",
    "courses": ["AP Biology"],
    "unit": "Bio 8: Ecology",
    "ced_topics": ["8.3", "8.4"],
    "concept": "With unlimited resources a population grows exponentially, dN/dt = r·N (a J-curve); limited resources impose a carrying capacity K, and logistic growth dN/dt = r·N·(K − N)/K slows as N nears K, is fastest at N = K/2 and stops at K (an S-curve) because of density-dependent factors",
    "description": "Starting from 50 individuals with r = 0.5 per year, an exponential J-curve shoots past 1,000 in about 6 years. A dashed carrying capacity K = 1,000 appears and the logistic S-curve is drawn beside it. A dot rides the S-curve carrying a tangent line: the slope is small at first, steepest at N = 500 (where dN/dt = 0.5 × 500 × 0.5 = 125 per year), and flat at K, where dN/dt = 0.",
    "tags": ["population growth", "exponential growth", "logistic growth", "carrying capacity", "dN/dt = rN", "J-curve and S-curve", "density-dependent factors", "per capita growth rate r", "limiting resources", "population ecology"],
    "aliases": ["difference between exponential and logistic growth", "what is carrying capacity", "when is a population growing fastest"],
    "example": "N₀ = 50, r = 0.5 per year, K = 1,000; fastest at N = 500, dN/dt = 125 per year",
}


class BioPopulationGrowth(BoardScene):
    def construct(self):
        self.title("Exponential vs logistic growth")
        ax, ex = board_axes((0, 16, 4), (0, 1200, 400), x_len=6.6, y_len=4.4, x_label="t (yr)", y_label="N", size=20)
        VGroup(ax, ex).move_to([-2.9, -0.1, 0])
        self.play(Create(ax), FadeIn(ex), run_time=0.8)
        r, N0, K = 0.5, 50, 1000
        expo = ax.plot(lambda t: N0 * np.exp(r * t), x_range=[0, np.log(1200 / N0) / r], color=C3, stroke_width=4)
        logi_f = lambda t: K / (1 + (K - N0) / N0 * np.exp(-r * t))
        logi = ax.plot(logi_f, x_range=[0, 16], color=C2, stroke_width=4)
        p1 = T("exponential: dN/dt = rN", SMALL, C3)
        p2 = T("logistic: dN/dt = rN(K − N)/K", SMALL, C2)
        p3 = T("N₀ = 50, r = 0.5 /yr, K = 1000", 24, GREY_A)
        panel = side_panel(p3, p1, p2, center_x=3.9, width=5.4, top=2.5, buff=0.3)
        self.play(Write(panel[0]), Write(panel[1]))
        self.play(Create(expo), run_time=1.6)
        self.caption("Unlimited resources: exponential J-curve.", wait=0.8)
        kl = DashedLine(ax.c2p(0, K), ax.c2p(16, K), color=HI, stroke_width=3)
        kt = T("K", MID, HI).next_to(ax.c2p(16, K), UP, buff=0.1)
        self.play(Create(kl), Write(kt))
        self.caption("Resources run out: carrying capacity K.", wait=0.6)
        self.play(Write(panel[2]), Create(logi), run_time=1.8)
        self.caption("Logistic growth slows as N nears K: an S-curve.", wait=0.6)

        tk = ValueTracker(1.0)
        def tangent():
            t = tk.get_value()
            n = logi_f(t)
            slope = r * n * (K - n) / K
            p = np.array(ax.c2p(t, n))
            q = np.array(ax.c2p(t + 1, n + slope))
            d = (q - p) / np.linalg.norm(q - p)
            return VGroup(Line(p - d * 0.9, p + d * 0.9, color=HI, stroke_width=4), Dot(p, radius=0.09, color=HI))
        tan = always_redraw(tangent)
        rate = always_redraw(lambda: T(f"dN/dt ≈ {r * logi_f(tk.get_value()) * (1 - logi_f(tk.get_value()) / K):.0f} per yr",
                                       SMALL, HI).move_to([3.9, -0.4, 0]))
        self.play(FadeIn(tan), FadeIn(rate))
        tm = np.log((K - N0) / N0) / r
        self.play(tk.animate.set_value(tm), run_time=2.0)
        half = T("fastest at N = K/2 = 500", SMALL, HI).move_to([3.9, -1.1, 0])
        self.play(Write(half), Create(DashedLine(ax.c2p(0, 500), ax.c2p(tm, 500), color=GREY_A, stroke_width=2)))
        self.caption("Steepest at N = K/2: 0.5 × 500 × 0.5 = 125 per year.", wait=1.0)
        self.play(tk.animate.set_value(15.5), run_time=1.8)
        self.caption("At K, births balance deaths: dN/dt = 0.", wait=1.2)
        self.ending("Is the population in your problem limited by K?")
