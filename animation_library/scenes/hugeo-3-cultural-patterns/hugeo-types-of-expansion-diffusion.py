import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-types-of-expansion-diffusion",
    "title": "Contagious, hierarchical and stimulus diffusion",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 3: Cultural Patterns and Processes",
    "ced_topics": ["3.4"],
    "concept": "Expansion diffusion comes in three forms: contagious (spreads to nearby people regardless of status, like a viral video), hierarchical (spreads first between larger or more powerful places or people, then down to smaller ones, like a new fashion jumping between big cities), and stimulus (the underlying idea spreads but the trait is changed to fit the local culture)",
    "description": "Panel 1: a grid of dots turns colour neighbour by neighbour from one corner, wave-like (contagious). Panel 2: cities drawn as circles sized by population light up biggest first, then the next tier, then small towns, with jumps across empty space (hierarchical). Panel 3: a square 'idea' travels to a new culture and arrives as a rounded variant of itself, e.g. a fast-food chain changing its menu to suit local diets (stimulus).",
    "tags": ["contagious diffusion", "hierarchical diffusion", "stimulus diffusion", "reverse hierarchical diffusion", "expansion diffusion", "cultural diffusion", "spread of innovations", "globalization of culture", "time-space compression", "hearth"],
    "aliases": ["contagious vs hierarchical diffusion", "what is stimulus diffusion", "examples of hierarchical diffusion"],
    "example": "contagious: a viral video; hierarchical: a fashion trend jumping between big cities first; stimulus: a menu adapted to local diets",
}


class HugeoTypesOfExpansionDiffusion(BoardScene):
    def construct(self):
        self.title("Three kinds of expansion diffusion")
        xs = [-4.5, 0, 4.5]
        heads = VGroup(T("contagious", SMALL, C2).move_to([xs[0], 2.45, 0]),
                       T("hierarchical", SMALL, C1).move_to([xs[1], 2.45, 0]),
                       T("stimulus", SMALL, C4).move_to([xs[2], 2.45, 0]))
        divs = VGroup(*[DashedLine([x, 2.6, 0], [x, -2.6, 0], color=GREY_D) for x in (-2.25, 2.25)])
        self.play(Create(divs), FadeIn(heads[0]), run_time=0.6)
        # contagious
        n, gap = 6, 0.55
        g = VGroup(*[Dot([xs[0] + (c - 2.5) * gap, 0.1 + (2.5 - r) * gap, 0], radius=0.1, color=GREY_B)
                     for r in range(n) for c in range(n)])
        self.play(FadeIn(g), run_time=0.4)
        for d in range(0, 2 * n - 1, 2):
            idx = [r * n + c for r in range(n) for c in range(n) if d <= r + c < d + 2]
            self.play(*[g[i].animate.set_color(C2) for i in idx], run_time=0.35)
        ex1 = T("viral video", 22, GREY_A).move_to([xs[0], -1.8, 0])
        self.play(FadeIn(ex1))
        self.caption("Contagious: neighbour to neighbour, like a wave.", color=C2, wait=0.8)

        # hierarchical
        self.play(FadeIn(heads[1]), run_time=0.3)
        cities = [((-1.2, 1.4), 0.42), ((1.3, 0.9), 0.38), ((0.2, -0.9), 0.34),
                  ((-0.6, 0.4), 0.2), ((1.4, -0.4), 0.2), ((-1.4, -0.6), 0.18),
                  ((0.5, 1.7), 0.1), ((-0.4, -1.5), 0.1), ((1.6, 1.8), 0.1), ((-1.7, 0.4), 0.1), ((0.6, 0.1), 0.1)]
        cs = VGroup(*[Circle(radius=r, color=GREY_B, stroke_width=3).set_fill(GREY_B, 0.3).move_to([xs[1] + x, y, 0])
                      for (x, y), r in cities])
        self.play(FadeIn(cs), run_time=0.4)
        tiers = [[0, 1, 2], [3, 4, 5], [6, 7, 8, 9, 10]]
        for t in tiers:
            self.play(*[cs[i].animate.set_color(C1).set_fill(C1, 0.6) for i in t], run_time=0.5)
        ex2 = T("fashion: big cities first", 22, GREY_A).move_to([xs[1], -2.1, 0])
        self.play(FadeIn(ex2))
        self.caption("Hierarchical: biggest places first, then smaller.", color=C1, wait=0.8)

        # stimulus
        self.play(FadeIn(heads[2]), run_time=0.3)
        idea = Square(side_length=0.9, color=C4, stroke_width=4).set_fill(C4, 0.4).move_to([xs[2], 1.4, 0])
        il = T("idea", 22, C4).next_to(idea, RIGHT, buff=0.15)
        self.play(FadeIn(idea), FadeIn(il))
        newc = RoundedRectangle(width=1.6, height=1.6, corner_radius=0.2, color=GREY_B, stroke_width=2).move_to([xs[2], -0.6, 0])
        nl = T("new culture", 22, GREY_A).next_to(newc, DOWN, buff=0.1)
        self.play(Create(newc), FadeIn(nl))
        adapted = Circle(radius=0.5, color=C4, stroke_width=4).set_fill(C4, 0.4).move_to(newc)
        self.play(idea.copy().animate.move_to(newc), run_time=0.8)
        self.play(Transform(self.mobjects[-1], adapted), run_time=0.8)
        ex3 = T("menu changed for local diets", 22, GREY_A).next_to(nl, DOWN, buff=0.1)
        self.play(FadeIn(ex3))
        self.caption("Stimulus: the idea spreads, but gets adapted.", color=C4, wait=1.2)
        self.ending("Which kind of spread does your example show?")
