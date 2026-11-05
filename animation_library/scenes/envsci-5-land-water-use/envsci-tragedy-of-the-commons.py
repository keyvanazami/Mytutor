import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-tragedy-of-the-commons",
    "title": "Tragedy of the commons and sustainable yield",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 5: Land and Water Use",
    "ced_topics": ["5.1", "5.8", "5.12"],
    "concept": "When a resource is shared and no one owns it, each user gains the full benefit of taking more but shares the cost of depletion, so the resource is overused; harvesting no more than the regrowth (a sustainable yield) keeps it going",
    "description": "A shared lake holds 20 fish and 4 boats each take 2 per season while only 3 regrow, so the stock falls 20 → 15 → 10 → 5 → 0 and the fishery collapses. A graph of regrowth against stock then shows the hump-shaped curve: regrowth is largest at half the carrying capacity, the maximum sustainable yield, and a catch above the hump cannot last.",
    "tags": ["tragedy of the commons", "common resource", "overfishing", "overgrazing", "fishery collapse", "maximum sustainable yield", "sustainable yield", "carrying capacity", "quotas", "shared resource"],
    "aliases": ["what is the tragedy of the commons", "why do fisheries collapse", "what is maximum sustainable yield"],
    "example": "20 fish, 4 boats × 2 fish per season, 3 regrow; MSY at half of carrying capacity",
}


class EnvsciTragedyOfTheCommons(BoardScene):
    def construct(self):
        self.title("Tragedy of the commons")
        lake = Ellipse(width=5.6, height=3.6, color=C1, fill_opacity=0.25).move_to([-3.4, 0.0, 0])
        lake_l = T("shared lake", 24, C1).next_to(lake, UP, buff=0.12)
        boats = VGroup()
        for p in ([-6.45, 0.0, 0], [-0.35, 0.0, 0], [-3.4, -2.2, 0], [-5.6, -1.75, 0]):
            boats.add(Polygon([-0.4, 0, 0], [0.4, 0, 0], [0.25, -0.25, 0], [-0.25, -0.25, 0], color=C3, fill_opacity=0.9).move_to(p))
        rng = np.random.default_rng(5)
        spots = []
        while len(spots) < 26:
            x, y = rng.uniform(-1, 1, 2)
            if x * x + y * y < 0.75 and all(np.hypot(x - a, y - b) > 0.2 for a, b in spots):
                spots.append((x, y))
        pos = [np.array([-3.4 + 2.6 * x, 1.6 * y, 0]) for x, y in spots]
        fish = [Dot(pos[i], radius=0.1, color=HI) for i in range(20)]
        self.play(FadeIn(lake), FadeIn(lake_l), FadeIn(boats), LaggedStart(*[FadeIn(f) for f in fish], lag_ratio=0.03), run_time=1.2)
        count = T("fish: 20", MID, HI).move_to([3.4, 2.2, 0])
        rule = VGroup(T("each season:", SMALL), T("4 boats × 2 = 8 caught", SMALL, C3), T("only 3 regrow", SMALL, C2)).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        rule.move_to([3.4, 0.9, 0])
        self.play(FadeIn(count), FadeIn(rule), run_time=0.6)
        self.caption("Everyone shares the lake; no one owns it.", wait=0.4)

        alive = list(fish)
        free = [p for p in pos[20:]]
        n = 20
        for season in range(4):
            caught = alive[:8] if len(alive) >= 8 else alive[:]
            alive = alive[len(caught):]
            moves = [f.animate.move_to(boats[k % 4].get_center()).set_opacity(0) for k, f in enumerate(caught)]
            n = max(0, n - 5)
            new_count = T(f"fish: {n}", MID, HI if n > 0 else RED_C).move_to(count)
            regrow = []
            if n > 0:
                for _ in range(3):
                    p = free.pop() if free else caught[0].get_center()
                    d = Dot(p, radius=0.1, color=C2)
                    regrow.append(d)
                    free.append(p)
            self.play(*moves, run_time=0.7)
            self.play(*[FadeIn(d, scale=0.3) for d in regrow], ReplacementTransform(count, new_count), run_time=0.5)
            for d in regrow:
                d.set_color(HI)
            alive = alive + regrow
            count = new_count
            if season == 0:
                self.caption("Each boat gains by taking more; the loss is shared.", color=C3, wait=0.3)
        self.caption("20 → 15 → 10 → 5 → 0: the fishery collapses.", color=RED_C, wait=0.6)

        self.play(FadeOut(rule), run_time=0.3)
        ax, ex = board_axes((0, 10, 5), (0, 6, 2), x_len=4.4, y_len=3.0, numbers=False, x_label="", y_label="")
        ax.move_to([3.6, -0.5, 0])
        xl = T("fish stock", 22, GREY_A).next_to(ax.c2p(7.5, 0), DOWN, buff=0.12)
        yl = T("regrowth", 22, GREY_A).rotate(PI / 2).next_to(ax.c2p(0, 3), LEFT, buff=0.15)
        hump = ax.plot(lambda s: 0.14 * s * (10 - s), x_range=[0, 10], color=C2, stroke_width=4)
        k = T("K", 22, GREY_A).next_to(ax.c2p(10, 0), DOWN, buff=0.1)
        half = T("K/2", 22, HI).next_to(ax.c2p(5, 0), DOWN, buff=0.1)
        peak = Dot(ax.c2p(5, 3.5), color=HI)
        guide = DashedLine(ax.c2p(5, 3.5), ax.c2p(5, 0), color=HI, stroke_width=2)
        msy = T("max sustainable yield", 22, HI).next_to(peak, UP, buff=0.12)
        self.play(Create(ax), FadeIn(xl), FadeIn(yl), FadeIn(k), Create(hump), run_time=1)
        self.play(FadeIn(peak), Create(guide), FadeIn(half), FadeIn(msy), run_time=0.8)
        self.caption("Regrowth peaks at half the carrying capacity.", color=HI, wait=0.5)
        over = DashedLine(ax.c2p(0, 5.3), ax.c2p(10, 5.3), color=RED_C, stroke_width=3)
        self.play(Create(over), run_time=0.6)
        self.caption("Catch above that peak (red) can never last.", color=RED_C, wait=1.4)
        self.ending("Who shares the resource in your example, and who pays?")
