import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-lewis-structure",
    "title": "Drawing a Lewis structure step by step (CO₂)",
    "courses": ["AP Chemistry"],
    "unit": "Chem 2: Compound Structure and Properties",
    "ced_topics": ["2.5", "2.6"],
    "concept": "To draw a Lewis diagram, count all valence electrons, connect the atoms with single bonds, complete the outer atoms' octets, then turn lone pairs into multiple bonds until every atom has an octet; formal charges of zero confirm the best structure",
    "description": "Sixteen valence-electron dots for CO₂ (4 + 6 + 6) sit in a pool; four move in to make two C–O single bonds, twelve fill the oxygens' octets as lone pairs, carbon is circled for having only four electrons, then one lone pair from each oxygen slides in to make O=C=O, and the formal charges O: 6 − 4 − 2 = 0 and C: 4 − 0 − 4 = 0 are checked.",
    "tags": ["lewis structure", "lewis dot diagram", "valence electrons", "octet rule", "double bond", "lone pairs", "formal charge", "CO2 lewis structure", "bonding pairs", "electron counting"],
    "aliases": ["how do I draw a lewis structure", "when do I make a double bond", "how to calculate formal charge"],
    "example": "CO₂: 16 valence electrons → O=C=O with two lone pairs on each O, all formal charges 0",
}


class ChemLewisStructure(BoardScene):
    def construct(self):
        self.title("Drawing a Lewis structure")
        y = -0.35
        o1 = T("O", BIG + 8, RED_B).move_to([-2.6, y, 0])
        c = T("C", BIG + 8, CHALK).move_to([0, y, 0])
        o2 = T("O", BIG + 8, RED_B).move_to([2.6, y, 0])
        self.play(FadeIn(VGroup(o1, c, o2)))
        pool = VGroup(*[Dot([-3.0 + i * 0.4, 2.3, 0], radius=0.09, color=HI) for i in range(16)])
        cnt = T("valence e⁻:  C 4  +  O 6  +  O 6  =  16", MID, HI).move_to([0, 1.6, 0])
        self.play(LaggedStart(*[FadeIn(d, scale=0.3) for d in pool], lag_ratio=0.05), Write(cnt), run_time=1.4)
        self.caption("Count valence electrons: 4 + 6 + 6 = 16.", wait=0.8)

        def pair_pos(cx, cy, horizontal):
            dd = np.array([0.11, 0, 0]) if horizontal else np.array([0, 0.11, 0])
            p = np.array([cx, cy, 0])
            return [p - dd, p + dd]

        # single bonds
        bpos = pair_pos(-1.3, y, False) + pair_pos(1.3, y, False)
        self.play(*[pool[i].animate.move_to(bpos[i]) for i in range(4)], run_time=1)
        b1 = Line([-2.15, y, 0], [-0.45, y, 0], color=CHALK, stroke_width=5)
        b2 = Line([0.45, y, 0], [2.15, y, 0], color=CHALK, stroke_width=5)
        self.play(ReplacementTransform(VGroup(pool[0], pool[1]), b1), ReplacementTransform(VGroup(pool[2], pool[3]), b2),
                  run_time=0.7)
        self.caption("Connect the atoms with single bonds: 4 used.", wait=0.6)

        lp = []
        for ox, side in ((-2.6, -1), (2.6, 1)):
            lp += pair_pos(ox, y + 0.5, True) + pair_pos(ox, y - 0.5, True) + pair_pos(ox + side * 0.5, y, False)
        self.play(*[pool[4 + i].animate.move_to(lp[i]) for i in range(12)], run_time=1.4)
        self.caption("Fill the outer atoms' octets: 12 more, all 16 used.", wait=0.6)
        ring = Circle(radius=0.45, color=C3, stroke_width=5).move_to(c)
        warn = T("C has only 4 e⁻", 26, C3).next_to(ring, UP, buff=0.15)
        self.play(Create(ring), FadeIn(warn))
        self.caption("Carbon is short of an octet.", wait=0.8)

        # bottom lone pair of each O becomes a second bond
        mv = [pool[6], pool[7], pool[12], pool[13]]
        tgt = pair_pos(-1.3, y - 0.12, True) + pair_pos(1.3, y - 0.12, True)
        self.play(*[m.animate.move_to(t) for m, t in zip(mv, tgt)], run_time=1)
        b1b = Line([-2.15, y - 0.12, 0], [-0.45, y - 0.12, 0], color=CHALK, stroke_width=5)
        b2b = Line([0.45, y - 0.12, 0], [2.15, y - 0.12, 0], color=CHALK, stroke_width=5)
        self.play(b1.animate.shift(UP * 0.12), b2.animate.shift(UP * 0.12),
                  ReplacementTransform(VGroup(pool[6], pool[7]), b1b),
                  ReplacementTransform(VGroup(pool[12], pool[13]), b2b), FadeOut(ring), FadeOut(warn), run_time=0.9)
        self.caption("Share lone pairs as double bonds: O=C=O.", wait=0.8)
        fc = VGroup(T("formal charge = valence − lone e⁻ − bonds", 28, GREY_A),
                    row(T("O: 6 − 4 − 2 = 0", MID, RED_B), T("C: 4 − 0 − 4 = 0", MID, CHALK), buff=0.9)
                    ).arrange(DOWN, buff=0.25).move_to([0, -1.85, 0])
        self.play(Write(fc), run_time=1.4)
        self.caption("Every atom has an octet and formal charge 0.", wait=1.5)
        self.ending("How many valence electrons does your molecule have?")
