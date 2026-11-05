import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-half-life-decay",
    "title": "Radioactive decay and half-life",
    "courses": ["AP Physics 2"],
    "unit": "Phys 15: Modern Physics",
    "ced_topics": ["15.7", "15.8"],
    "concept": "Each unstable nucleus decays at random, but in a large sample half of the remaining nuclei decay in every half-life, so N = N₀(1/2)^(t/t½) and the decay curve never reaches zero in a straight line",
    "description": "A grid of 64 nuclei with a 5-day half-life: after each 5 days a random half of the remaining nuclei flash and turn grey while a graph of N against time plots 64, 32, 16, 8 and 4 and a smooth decay curve is drawn through them. A panel shows N = N₀(1/2)^(t/t½).",
    "tags": ["half-life", "radioactive decay", "exponential decay", "N = N0 (1/2)^(t/T)", "nuclear decay", "random decay", "remaining nuclei", "decay curve", "activity", "number of half-lives"],
    "aliases": ["how much is left after three half-lives", "what does half-life mean", "why doesn't a sample decay all at once"],
    "example": "64 nuclei, half-life 5 days: 32, 16, 8, 4 left after 5, 10, 15, 20 days",
}


class P2HalfLifeDecay(BoardScene):
    def construct(self):
        self.title("Half-life")
        nuc = VGroup(*[Circle(radius=0.19, color=C2, stroke_width=2).set_fill(C2, 0.8)
                       .move_to([-6.0 + 0.5 * (i % 8), 2.1 - 0.5 * (i // 8), 0]) for i in range(64)])
        self.play(LaggedStart(*[FadeIn(n) for n in nuc], lag_ratio=0.01), run_time=1.0)
        ax, ex = board_axes((0, 22, 5), (0, 72, 16), x_len=5.2, y_len=3.8, x_label="t (days)", y_label="N", size=20)
        VGroup(ax, ex).move_to([3.0, 0.1, 0])
        self.play(Create(ax), FadeIn(ex), run_time=0.8)
        pts = VGroup(Dot(ax.c2p(0, 64), color=HI))
        self.play(FadeIn(pts[0]))
        cnt = T("N = 64", MID, HI).move_to([-4.25, -2.2, 0])
        self.add(cnt)
        self.caption("64 radioactive nuclei; half-life 5 days.", wait=1.0)
        rng = np.random.default_rng(5)
        alive = list(range(64))
        caps = ["After 5 days, half have decayed: 32 left.", "Another 5 days: half of the rest, 16 left.", None, None]
        for k in range(4):
            go = rng.choice(alive, size=len(alive) // 2, replace=False)
            alive = [a for a in alive if a not in set(go)]
            n = len(alive)
            d = Dot(ax.c2p(5 * (k + 1), n), color=HI)
            new = T(f"N = {n}", MID, HI).move_to(cnt)
            self.play(*[nuc[i].animate.set_fill(GREY_D, 0.6).set_stroke(GREY_B) for i in go],
                      *[Flash(nuc[i], color=HI, line_length=0.12, flash_radius=0.25) for i in go[:6]],
                      FadeIn(d), ReplacementTransform(cnt, new), run_time=0.9)
            cnt = new
            pts.add(d)
            if caps[k]:
                self.caption(caps[k], wait=1.2)
        curve = ax.plot(lambda t: 64 * 0.5 ** (t / 5), x_range=[0, 20], color=HI, stroke_width=3)
        self.play(Create(curve), run_time=1.0)
        self.caption("Then 8, then 4: halved every 5 days.", wait=0.8)
        f = T("N = N₀ (1/2)^(t / t½)", SMALL, HI).move_to([3.4, 2.4, 0])
        self.play(Write(f))
        self.caption("Which nucleus goes next is random; t½ is fixed.", wait=1.4)
        self.ending("How many half-lives fit into the time in your problem?")
