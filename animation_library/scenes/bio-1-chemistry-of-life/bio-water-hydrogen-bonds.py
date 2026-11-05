import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-water-hydrogen-bonds",
    "title": "Water is polar: hydrogen bonds between water molecules",
    "courses": ["AP Biology"],
    "unit": "Bio 1: Chemistry of Life",
    "ced_topics": ["1.1"],
    "concept": "Oxygen is more electronegative than hydrogen, so a water molecule is polar (partial negative O, partial positive H) and neighbouring molecules attract by hydrogen bonds, which give water cohesion, adhesion, surface tension and a high specific heat",
    "description": "One large water molecule: the shared electrons slide toward oxygen, so O gets δ− and each H gets δ+. Then a cluster of water molecules: each δ+ hydrogen points at the δ− oxygen of a neighbour and dashed hydrogen bonds appear one by one; they flicker (break and re-form) and the properties they cause are listed: cohesion, surface tension, high specific heat.",
    "tags": ["hydrogen bonding", "polarity of water", "polar covalent bond", "partial charges", "electronegativity", "cohesion", "adhesion", "surface tension", "high specific heat", "properties of water"],
    "aliases": ["why is water polar", "what is a hydrogen bond in water", "why does water have cohesion"],
    "example": "H₂O: O δ−, H δ+, each molecule hydrogen bonds to its neighbours",
}


def _u(deg):
    return np.array([np.cos(np.radians(deg)), np.sin(np.radians(deg)), 0.0])


def water(o, ang, s=1.0):
    """A water molecule: O at o, the two H's spread ±52° about direction ang.
    Returns (group, list of H positions)."""
    o = np.array(o, dtype=float)
    r_o, r_h, d = 0.3 * s, 0.19 * s, 0.6 * s
    O = atom("O", C3, radius=r_o, size=int(24 * s)).move_to(o)
    g, hp = VGroup(), []
    for a in (ang - 52.25, ang + 52.25):
        p = o + _u(a) * d
        hp.append(p)
        g.add(Line(o + _u(a) * r_o, p - _u(a) * r_h, color=GREY_A, stroke_width=4 * s))
        g.add(atom("H", C1, radius=r_h, size=int(18 * s)).move_to(p))
    g.add(O)
    return g, hp


class BioWaterHydrogenBonds(BoardScene):
    def construct(self):
        self.title("Water and hydrogen bonds")
        big_o = np.array([-4.3, 0.6, 0])
        big, bhp = water(big_o, -90, s=2.0)
        self.play(FadeIn(big), run_time=0.8)
        # shared electron pairs slide toward oxygen
        es = VGroup(*[Dot((big_o + p) / 2, radius=0.08, color=HI) for p in bhp])
        self.play(FadeIn(es))
        self.play(*[e.animate.move_to(big_o + (p - big_o) * 0.42) for e, p in zip(es, bhp)], run_time=1.2)
        self.caption("Oxygen pulls the shared electrons closer.", wait=1.0)
        dm = T("δ−", MID, C3).next_to(big[-1], UP, buff=0.15)
        dps = VGroup(*[T("δ+", MID, C1).next_to(big[i], DOWN, buff=0.12) for i in (1, 3)])
        self.play(Write(dm), Write(dps))
        self.caption("So O is partly negative and each H partly positive.", wait=1.3)

        # a cluster: each H points at a neighbour's O
        base = np.array([2.6, 0.9, 0])
        mols, bonds = VGroup(), VGroup()
        a, ahp = water(base, -90)
        mols.add(a)
        specs = [(ahp[0], -142.25, -170), (ahp[1], -37.75, -10)]
        outer = []
        for hpos, d, ang in specs:
            o2 = hpos + _u(d) * 0.95
            m, hp2 = water(o2, ang)
            mols.add(m)
            bonds.add(DashedLine(hpos + _u(d) * 0.2, o2 - _u(d) * 0.3, color=HI, stroke_width=4, dash_length=0.08))
            outer.append((o2, hp2, ang))
        # one above whose H points down at A's O
        top_o = base + UP * (0.95 + 0.6)
        t, thp = water(top_o, -37.75)
        mols.add(t)
        bonds.add(DashedLine(base + UP * 0.3, thp[0] + DOWN * 0.2, color=HI, stroke_width=4, dash_length=0.08))
        # two more hanging off the outer molecules
        for (o2, hp2, ang), ang3 in ((outer[0], -150), (outer[1], -30)):
            d = ang - 52.25
            hpos = hp2[0]
            o3 = hpos + _u(d) * 0.95
            m3, _ = water(o3, ang3)
            mols.add(m3)
            bonds.add(DashedLine(hpos + _u(d) * 0.2, o3 - _u(d) * 0.3, color=HI, stroke_width=4, dash_length=0.08))
        cluster = VGroup(mols, bonds)
        self.play(LaggedStart(*[FadeIn(m, scale=0.8) for m in mols], lag_ratio=0.15), run_time=1.4)
        self.play(LaggedStart(*[Create(b) for b in bonds], lag_ratio=0.25), run_time=1.6)
        lab = T("hydrogen bond", SMALL, HI).move_to([5.0, 2.6, 0])
        arr = Arrow(lab.get_bottom(), bonds[2].get_center() + RIGHT * 0.05, buff=0.1, color=HI, stroke_width=3,
                    max_tip_length_to_length_ratio=0.15)
        self.play(Write(lab), GrowArrow(arr))
        self.caption("δ+ H of one water attracts δ− O of the next.", wait=1.3)
        for _ in range(2):
            self.play(bonds.animate.set_opacity(0.15), run_time=0.4)
            self.play(bonds.animate.set_opacity(1), run_time=0.4)
        self.caption("Each bond is weak, but they constantly re-form.", wait=1.0)
        props = T("→ cohesion · surface tension · high specific heat", SMALL, C2).move_to([0, -2.3, 0])
        self.play(Write(props))
        self.caption("Together they make water stick and resist heating.", wait=1.6)
        self.ending("Which property of water does your question use?")
