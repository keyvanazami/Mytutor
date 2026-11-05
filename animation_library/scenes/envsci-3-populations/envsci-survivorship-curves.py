import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-survivorship-curves",
    "title": "Survivorship curves: Type I, II and III",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 3: Populations",
    "ced_topics": ["3.2", "3.3"],
    "concept": "A survivorship curve plots how many of a cohort are still alive at each age (log scale): Type I species (mostly K-selected) survive until old age, Type II die at a steady rate, and Type III (mostly r-selected) die mostly when young",
    "description": "On axes of survivors (log scale, 1 to 1000) against percent of maximum life span, a dot runs down each curve in turn: Type I stays near 1000 then drops late (humans, elephants), Type II falls in a straight line (songbirds, squirrels), Type III plunges early then levels off (oysters, fish, many plants). Labels tie Type I to K-selected and Type III to r-selected species.",
    "tags": ["survivorship curve", "Type I survivorship", "Type II survivorship", "Type III survivorship", "r-selected species", "K-selected species", "life history strategy", "mortality by age", "log scale survivors", "parental care"],
    "aliases": ["how to read a survivorship curve", "which survivorship curve do humans have", "how are r and K species related to survivorship curves"],
    "example": "start 1000 individuals; humans (I), songbirds (II), oysters (III)",
}


class EnvsciSurvivorshipCurves(BoardScene):
    def construct(self):
        self.title("Survivorship curves")
        ax, ex = board_axes((0, 100, 25), (0, 3, 1), x_len=6.6, y_len=4.4, numbers=False,
                            x_label="", y_label="", size=20)
        VGroup(ax).move_to([-2.3, 0.1, 0])
        labs = VGroup(*[T(v, 20, GREY_A).next_to(ax.c2p(0, k), LEFT, buff=0.12) for k, v in enumerate(["1", "10", "100", "1000"])])
        labs.add(*[T(str(x), 20, GREY_A).next_to(ax.c2p(x, 0), DOWN, buff=0.12) for x in (25, 50, 75, 100)])
        yl = T("survivors (log)", 22, GREY_A).next_to(ax.c2p(0, 3), UP, buff=0.15).shift(RIGHT * 0.6)
        xl = T("% of maximum life span", 22, GREY_A).next_to(ax.x_axis, DOWN, buff=0.45)
        self.play(Create(ax), FadeIn(labs), FadeIn(yl), FadeIn(xl), run_time=1)
        self.caption("Follow 1000 newborns: how many are left at each age?", wait=0.6)

        f1 = lambda x: 3 - 3 * (x / 100) ** 6
        f2 = lambda x: 3 - 3 * x / 100
        f3 = lambda x: 3 * (1 - (1 - np.exp(-x / 6)) * 0.72) - 0.84 * (x / 100) ** 3
        specs = [(f1, C1, "Type I", "humans, elephants"),
                 (f2, C2, "Type II", "songbirds, squirrels"),
                 (f3, C3, "Type III", "oysters, fish, plants")]
        caps = ["Type I: most live long; deaths come late.",
                "Type II: the same fraction dies at every age.",
                "Type III: huge numbers die young; few survive."]
        panel_items = []
        for i, (f, col, name, ex_) in enumerate(specs):
            curve = ax.plot(f, x_range=[0, 100], color=col, stroke_width=5)
            dot = Dot(ax.c2p(0, 3), color=col, radius=0.1)
            self.add(dot)
            self.play(Create(curve), MoveAlongPath(dot, curve), run_time=1.6, rate_func=linear)
            self.remove(dot)
            item = VGroup(T(name, SMALL, col), T(ex_, 22, CHALK)).arrange(DOWN, aligned_edge=LEFT, buff=0.08)
            panel_items.append(item)
            pos = side_panel(*[p.copy() for p in panel_items], center_x=4.6, width=4.0, top=2.5, buff=0.35)
            item.move_to(pos[-1])
            self.play(FadeIn(item, shift=LEFT * 0.2), run_time=0.5)
            self.caption(caps[i], color=col, wait=0.8)
        k = VGroup(T("K-selected:", 24, C1), T("few young, much care", 22, C1)).arrange(DOWN, aligned_edge=LEFT, buff=0.06)
        r = VGroup(T("r-selected:", 24, C3), T("many young, little care", 22, C3)).arrange(DOWN, aligned_edge=LEFT, buff=0.06)
        kr = VGroup(k, r).arrange(DOWN, aligned_edge=LEFT, buff=0.2).next_to(panel_items[-1], DOWN, buff=0.4)
        kr.align_to(panel_items[0], LEFT)
        self.play(FadeIn(k, shift=LEFT * 0.2), run_time=0.5)
        self.play(FadeIn(r, shift=LEFT * 0.2), run_time=0.5)
        self.caption("Type I ≈ K-selected; Type III ≈ r-selected.", color=HI, wait=1.6)
        self.ending("When do most individuals die in your species?")
