import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-trophic-cascade",
    "title": "Food webs and keystone species: a trophic cascade",
    "courses": ["AP Biology"],
    "unit": "Bio 8: Ecology",
    "ced_topics": ["8.5", "8.7"],
    "concept": "In a food web arrows point from the organism eaten to the eater (the direction energy flows); removing a keystone predator releases its prey, whose larger numbers then deplete the level below, so the effect cascades down the trophic levels",
    "description": "A kelp-forest food chain: kelp → sea urchin → sea otter, with arrows pointing the way energy flows and a population bar beside each. The otters are then removed (crossed out): the urchin bar grows long, then the kelp bar shrinks to a stub as urchins overgraze it, with ↑ and ↓ markers. Otters are labelled a keystone species.",
    "tags": ["food web", "trophic cascade", "keystone species", "energy flow arrows", "predator removal", "sea otter sea urchin kelp", "top-down control", "community ecology", "disruptions to ecosystems", "trophic levels"],
    "aliases": ["which way do food web arrows point", "what happens if a predator is removed", "what is a keystone species"],
    "example": "sea otters eat sea urchins, which eat kelp; otters removed → urchins up, kelp down",
}


class BioTrophicCascade(BoardScene):
    def construct(self):
        self.title("Food webs: a trophic cascade")
        names = ["sea otter", "sea urchin", "kelp"]
        cols = [C4, C3, C2]
        ys = [1.9, 0.15, -1.6]
        nodes = VGroup(*[box(n, c, MID, width=2.6, height=0.9).move_to([-3.75, y, 0]) for n, c, y in zip(names, cols, ys)])
        arrows = VGroup(link(nodes[2], nodes[1], color=HI, stroke_width=5), link(nodes[1], nodes[0], color=HI, stroke_width=5))
        roles = VGroup(*[T(r, 22, GREY_A).next_to(nodes[i], LEFT, buff=0.15) for i, r in
                         enumerate(["predator", "herbivore", "producer"])])
        for r in roles:
            if r.get_left()[0] < -6.7:
                r.next_to(nodes[list(roles).index(r)], DOWN, buff=0.08)
        self.play(LaggedStart(*[FadeIn(n) for n in nodes[::-1]], lag_ratio=0.3), run_time=1.0)
        self.play(*[GrowArrow(a) for a in arrows], FadeIn(roles))
        self.caption("Arrows point from the food to the eater: energy flow.", wait=0.8)

        x0 = -1.6
        head = T("population", SMALL, GREY_A).move_to([1.2, 2.75, 0])
        def bar(i, L):
            return Rectangle(width=L, height=0.55, stroke_width=0).set_fill(cols[i], 0.75).move_to([x0 + L / 2, ys[i], 0])
        bars = VGroup(bar(0, 3.2), bar(1, 1.3), bar(2, 4.6))
        self.play(Write(head), *[GrowFromEdge(b, LEFT) for b in bars], run_time=1.0)
        self.caption("Otters keep the urchins in check, so kelp thrives.", wait=0.8)

        cross = VGroup(Line(nodes[0].get_corner(UL), nodes[0].get_corner(DR), color=RED, stroke_width=6),
                       Line(nodes[0].get_corner(DL), nodes[0].get_corner(UR), color=RED, stroke_width=6))
        self.play(Create(cross), Transform(bars[0], bar(0, 0.25)), nodes[0].animate.set_opacity(0.4), run_time=1.0)
        self.caption("Now remove the otters...", wait=0.4)
        up = T("↑", BIG, C3).move_to([x0 + 5.3, ys[1], 0])
        self.play(Transform(bars[1], bar(1, 4.8)), FadeIn(up, shift=UP * 0.3), run_time=1.2)
        self.caption("Urchins boom with no predator to eat them.", wait=0.6)
        down = T("↓", BIG, C2).move_to([x0 + 5.3, ys[2], 0])
        self.play(Transform(bars[2], bar(2, 0.7)), FadeIn(down, shift=DOWN * 0.3), run_time=1.2)
        self.caption("They overgraze the kelp: a trophic cascade.", wait=0.8)
        ks = T("keystone species", SMALL, HI)
        ks.move_to([0.0, ys[0], 0]).align_to([-1.0, 0, 0], LEFT)
        self.play(Write(ks))
        self.caption("Otters are a keystone species: few, but vital.", wait=1.3)
        self.ending("What happens to each level when your species is removed?")
