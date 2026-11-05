import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-vsepr-shapes",
    "title": "VSEPR: electron domains and molecular shape",
    "courses": ["AP Chemistry"],
    "unit": "Chem 2: Compound Structure and Properties",
    "ced_topics": ["2.7"],
    "concept": "Electron domains (bonds and lone pairs) around a central atom spread as far apart as possible; the molecular shape names only the atoms, and lone pairs repel more strongly, squeezing bond angles and often making the molecule polar",
    "description": "CH₄, NH₃ and H₂O are each drawn with four electron domains in a tetrahedral arrangement (sp³); one H on N and two on O turn into lone-pair lobes, the shapes are named tetrahedral 109.5°, trigonal pyramidal 107° and bent 104.5°, and a net dipole arrow appears on bent H₂O while symmetric CH₄ stays nonpolar.",
    "tags": ["VSEPR", "molecular geometry", "electron domains", "lone pairs", "bond angle", "tetrahedral", "trigonal pyramidal", "bent", "molecular polarity", "sp3 hybridization"],
    "aliases": ["what is the shape of NH3", "why is water bent", "how do lone pairs change bond angle"],
    "example": "CH₄ 109.5°, NH₃ 107°, H₂O 104.5°, all four electron domains",
}

DIRS = [np.array([0, 1.15, 0]), np.array([-1.1, -0.45, 0]), np.array([0.5, -0.95, 0]), np.array([1.1, -0.3, 0])]
KIND = ["line", "line", "wedge", "dash"]


def bond(c, d, kind):
    end = c + d * 0.78
    st = c + d / np.linalg.norm(d) * 0.38
    if kind == "line":
        return Line(st, end, color=CHALK, stroke_width=5)
    if kind == "dash":
        return DashedLine(st, end, color=CHALK, stroke_width=4, dash_length=0.08)
    perp = np.array([-d[1], d[0], 0]) / np.linalg.norm(d)
    return Polygon(st, end + perp * 0.12, end - perp * 0.12, color=CHALK, stroke_width=1).set_fill(CHALK, 1)


def lone_pair(c, d):
    u = d / np.linalg.norm(d)
    e = Ellipse(width=0.55, height=0.95, color=C4, stroke_width=3).set_fill(C4, 0.25)
    e.rotate(np.arctan2(u[1], u[0]) - PI / 2).move_to(c + u * 0.85)
    p = np.array([-u[1], u[0], 0])
    dots = VGroup(Dot(c + u * 0.9 + p * 0.1, radius=0.06, color=CHALK), Dot(c + u * 0.9 - p * 0.1, radius=0.06, color=CHALK))
    return VGroup(e, dots)


class ChemVseprShapes(BoardScene):
    def construct(self):
        self.title("VSEPR shapes")
        specs = [("C", "CH₄", GREY_D, -4.4, 0, "tetrahedral", "109.5°"), ("N", "NH₃", BLUE_D, 0, 1, "trigonal pyramidal", "107°"),
                 ("O", "H₂O", RED_D, 4.4, 2, "bent", "104.5°")]
        mols = []
        for sym, name, col, x, nlp, shape, ang in specs:
            c = np.array([x, 0.55, 0])
            cen = atom(sym, col, 0.38, size=30).move_to(c)
            parts = []
            for d, k in zip(DIRS, KIND):
                parts.append(VGroup(bond(c, d, k), atom("H", GREY_B, 0.26, size=24).move_to(c + d)))
            lab = T(name, MID, HI).move_to([x, 2.5, 0])
            mols.append((c, cen, parts, lab, nlp, shape, ang))
        for c, cen, parts, lab, *_ in mols:
            self.play(FadeIn(cen), FadeIn(lab), LaggedStart(*[GrowFromPoint(p, c) for p in parts], lag_ratio=0.1), run_time=0.8)
        self.caption("Four electron domains spread out as a tetrahedron.", wait=1.0)
        order = [0, 3]
        anims = []
        for c, cen, parts, lab, nlp, *_ in mols:
            for j in order[:nlp]:
                anims.append(ReplacementTransform(parts[j], lone_pair(c, DIRS[j])))
        self.play(*anims, run_time=1.4)
        self.caption("Swap bonds for lone pairs: N has 1, O has 2.", wait=1.0)
        names = VGroup()
        for c, cen, parts, lab, nlp, shape, ang in mols:
            g = VGroup(T(shape, 30, C2), T(ang, MID, CHALK), T(f"{nlp} lone pair" + ("s" if nlp != 1 else ""), 26, C4)
                       ).arrange(DOWN, buff=0.12).move_to([c[0], -1.65, 0])
            names.add(g)
        self.play(LaggedStart(*[FadeIn(n, shift=UP * 0.2) for n in names], lag_ratio=0.25), run_time=1.4)
        self.caption("Shape names only the atoms, not the lone pairs.", wait=1.2)
        self.play(*[Indicate(n[1], color=HI) for n in names], run_time=1)
        self.caption("Lone pairs push harder: the angle gets squeezed.", wait=1.2)
        c = mols[2][0]
        dir_ = -(DIRS[1] + DIRS[2]) / np.linalg.norm(DIRS[1] + DIRS[2])
        st = c + np.array([1.55, -1.0, 0])
        dip = Arrow(st, st + dir_ * 1.5, buff=0, color=HI, stroke_width=7, max_tip_length_to_length_ratio=0.22)
        dl = T("dipole", 26, HI).next_to(st, DOWN, buff=0.1)
        self.play(GrowArrow(dip), FadeIn(dl))
        self.caption("Bent H₂O is polar; symmetric CH₄ is nonpolar.", wait=1.4)
        self.ending("How many lone pairs are on your central atom?")
