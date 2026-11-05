import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-dehydration-hydrolysis",
    "title": "Dehydration synthesis and hydrolysis",
    "courses": ["AP Biology"],
    "unit": "Bio 1: Chemistry of Life",
    "ced_topics": ["1.3"],
    "concept": "Monomers are joined into polymers by dehydration synthesis, which removes one water (an OH from one monomer and an H from the other) for every covalent bond made; hydrolysis adds a water to break that bond",
    "description": "Two glucose rings sit side by side with an OH facing each other. The OH from the left ring and the H from the right ring leave together as H₂O, and the remaining O bridges the rings (maltose). A chain of four monomers then forms with three waters released, and finally a water molecule flies back in and splits one bond: hydrolysis.",
    "tags": ["dehydration synthesis", "condensation reaction", "hydrolysis", "monomer and polymer", "glycosidic linkage", "covalent bond", "water released", "macromolecules", "maltose from glucose", "breaking polymers"],
    "aliases": ["how are monomers joined", "what is the difference between dehydration synthesis and hydrolysis", "how many waters are released making a polymer"],
    "example": "glucose + glucose → maltose + H₂O; 4 monomers release 3 H₂O",
}


def ring(label, color):
    hexa = RegularPolygon(6, color=color, stroke_width=4).set_fill(color, 0.25).scale(1.05)
    return VGroup(hexa, T(label, 24).move_to(hexa))


class BioDehydrationHydrolysis(BoardScene):
    def construct(self):
        self.title("Dehydration synthesis and hydrolysis")
        a = ring("glucose", C1).move_to([-3.0, 1.2, 0])
        b = ring("glucose", C2).move_to([3.0, 1.2, 0])
        oh_a = VGroup(T("O", MID, C3), T("H", MID, CHALK)).arrange(RIGHT, buff=0.05).next_to(a, RIGHT, buff=0.15)
        h_b, o_b = T("H", MID, CHALK), T("O", MID, C3)
        ho_b = VGroup(h_b, o_b).arrange(RIGHT, buff=0.05).next_to(b, LEFT, buff=0.15)
        bond_a = Line(a.get_right(), oh_a.get_left(), color=GREY_A, stroke_width=4)
        bond_b = Line(ho_b.get_right(), b.get_left(), color=GREY_A, stroke_width=4)
        self.play(FadeIn(a), FadeIn(b), Write(oh_a), Write(ho_b), Create(bond_a), Create(bond_b))
        self.caption("Two monomers, each with an –OH at the edge.", wait=1.0)

        # OH from left ring + H from right ring leave as water
        water = T("H₂O", BIG, C1).move_to([0, -0.6, 0])
        leaving = VGroup(oh_a, h_b)
        self.play(oh_a.animate.set_color(HI), h_b.animate.set_color(HI), run_time=0.5)
        self.play(ReplacementTransform(leaving, water), FadeOut(bond_a), run_time=1.2)
        # the remaining O bridges the two rings
        self.play(VGroup(b, o_b, bond_b).animate.shift(LEFT * 1.6), a.animate.shift(RIGHT * 1.0), run_time=1.0)
        bridge = Line(a.get_right(), o_b.get_left(), color=HI, stroke_width=6)
        self.play(Create(bridge))
        out = Arrow(water.get_bottom() + DOWN * 0.05, water.get_bottom() + DOWN * 0.8, buff=0, color=C1, stroke_width=5)
        name = T("covalent bond (glycosidic linkage)", SMALL, HI).next_to(VGroup(a, b), UP, buff=0.25)
        self.play(Write(name), GrowArrow(out))
        self.caption("Dehydration synthesis: lose one H₂O, make one bond.", wait=1.4)

        self.play(FadeOut(VGroup(a, b, o_b, bond_b, bridge, name, water, out)))
        # a chain of four monomers releases three waters
        cols = [C1, C2, C4, C3]
        mons = VGroup(*[Circle(radius=0.55, color=c, stroke_width=4).set_fill(c, 0.3) for c in cols])
        mons.arrange(RIGHT, buff=1.2).move_to([0, 1.2, 0])
        self.play(LaggedStart(*[FadeIn(m) for m in mons], lag_ratio=0.15))
        links, waters = VGroup(), VGroup()
        for i in range(3):
            l = Line(mons[i].get_right(), mons[i + 1].get_left(), color=HI, stroke_width=6)
            w = T("H₂O", SMALL, C1).move_to(l.get_center())
            links.add(l)
            waters.add(w)
        for i in range(3):
            self.play(Create(links[i]), FadeIn(waters[i]), run_time=0.35)
            self.play(waters[i].animate.shift(DOWN * (1.6 + 0.0 * i)), run_time=0.45)
        cnt = T("4 monomers → 3 bonds → 3 H₂O released", SMALL, C1).move_to([0, -1.6, 0])
        self.play(Write(cnt))
        self.caption("n monomers joined: n − 1 waters removed.", wait=1.3)

        # hydrolysis: water goes back in and splits a bond
        w = waters[1]
        self.play(FadeOut(cnt), w.animate.move_to(links[1].get_center() + UP * 0.0).set_color(HI), run_time=0.9)
        self.play(FadeOut(links[1]), FadeOut(w),
                  VGroup(mons[2], mons[3], links[2]).animate.shift(RIGHT * 0.8),
                  VGroup(mons[0], mons[1], links[0]).animate.shift(LEFT * 0.8), run_time=1.0)
        hyd = T("hydrolysis: add H₂O, break the bond", MID, HI).move_to([0, -1.6, 0])
        self.play(Write(hyd))
        self.caption("Hydrolysis is the reverse: water splits the polymer.", wait=1.5)
        self.ending("Is your process building a polymer or breaking one?")
