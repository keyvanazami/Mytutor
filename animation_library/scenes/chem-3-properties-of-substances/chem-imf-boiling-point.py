import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-imf-boiling-point",
    "title": "Intermolecular forces and boiling point",
    "courses": ["AP Chemistry"],
    "unit": "Chem 3: Properties of Substances and Mixtures",
    "ced_topics": ["3.1"],
    "concept": "Boiling separates whole molecules by overcoming intermolecular forces (covalent bonds stay intact), so stronger intermolecular forces (London dispersion < dipole-dipole < hydrogen bonding, for similar sizes) mean a higher boiling point",
    "description": "Two water molecules with δ− oxygens and δ+ hydrogens are held by a dashed hydrogen bond; when heated they drift apart whole, with their O–H bonds unbroken; then a bar chart grows the boiling points of CH₄ (112 K, London dispersion only), H₂S (213 K, dipole-dipole) and H₂O (373 K, hydrogen bonding).",
    "tags": ["intermolecular forces", "IMF", "boiling point", "hydrogen bonding", "dipole-dipole", "london dispersion forces", "polarity", "vapor pressure", "boiling breaks IMFs not bonds", "compare boiling points"],
    "aliases": ["which substance has the higher boiling point", "does boiling break covalent bonds", "why does water have a high boiling point"],
    "example": "CH₄ 112 K (LDF), H₂S 213 K (dipole-dipole), H₂O 373 K (H-bonding)",
}


def water(o_pos, ang):
    """O ball with two H's; ang = direction (radians) the H's bisect."""
    o_pos = np.array(o_pos, dtype=float)
    o = atom("O", RED_D, 0.45, size=32).move_to(o_pos)
    hs, bonds = VGroup(), VGroup()
    for s in (-1, 1):
        a = ang + s * np.radians(52)
        u = np.array([np.cos(a), np.sin(a), 0])
        p = o_pos + 0.95 * u
        bonds.add(Line(o_pos + u * 0.45, p - u * 0.3, color=CHALK, stroke_width=7))
        hs.add(atom("H", GREY_B, 0.3, size=24).move_to(p))
    return VGroup(bonds, o, hs)


class ChemImfBoilingPoint(BoardScene):
    def construct(self):
        self.title("IMFs and boiling point")
        a = water([-5.4, -0.2, 0], 0.0)
        h_top = a[2][1].get_center()
        b_o = h_top + np.array([1.6, 0.3, 0])
        b = water(b_o, np.radians(10))
        hb = DashedLine(h_top, b_o, color=HI, stroke_width=5, dash_length=0.1, buff=0.3)
        dm = T("δ−", 26, C1).next_to(a[1], LEFT, buff=0.08)
        dp = T("δ+", 26, C3).next_to(a[2][1], DOWN, buff=0.06).shift(RIGHT * 0.15)
        hbl = T("hydrogen bond", 26, HI).next_to(hb, DOWN, buff=0.3).shift(RIGHT * 0.4)
        self.play(FadeIn(a), FadeIn(b), run_time=0.8)
        self.play(FadeIn(dm), FadeIn(dp), Create(hb), FadeIn(hbl), run_time=1)
        self.caption("δ+ H of one water attracts δ− O of the next.", wait=0.8)
        self.play(FadeOut(hb), FadeOut(dm), FadeOut(dp), FadeOut(hbl),
                  a.animate.shift(LEFT * 0.3 + DOWN * 1.3).rotate(0.4),
                  b.animate.shift(RIGHT * 0.3 + UP * 0.5).rotate(-0.5), run_time=1.8)
        ok = T("O–H bonds intact", 26, C2).move_to([-3.3, -1.0, 0])
        self.play(FadeIn(ok), Indicate(a[0], color=C2), Indicate(b[0], color=C2))
        self.caption("Boiling pulls molecules apart; bonds stay whole.", wait=1.0)

        ax = Axes(x_range=[0, 3, 1], y_range=[0, 400, 100], x_length=4.8, y_length=3.9,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": False, "include_ticks": False})
        ax.move_to([3.9, 0.3, 0])
        yl = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(0, v), LEFT, buff=0.1) for v in (100, 200, 300, 400)])
        yt = T("boiling point (K)", 24, GREY_A).next_to(ax.c2p(0, 400), UP, buff=0.15).shift(RIGHT * 0.8)
        self.play(Create(ax), FadeIn(yl), FadeIn(yt), run_time=0.8)
        data = [("CH₄", 112, "LDF only", C1), ("H₂S", 213, "dipole", C2), ("H₂O", 373, "H-bond", C3)]
        for i, (nm, bp, imf, col) in enumerate(data):
            p0, p1 = ax.c2p(i + 0.2, 0), ax.c2p(i + 0.8, bp)
            bar = Rectangle(width=p1[0] - p0[0], height=p1[1] - p0[1], stroke_color=col, stroke_width=3,
                            fill_color=col, fill_opacity=0.5).move_to((p0 + p1) / 2)
            v = T(str(bp), 24, col).next_to(bar, UP, buff=0.08)
            n = T(nm, 28, CHALK).next_to(ax.c2p(i + 0.5, 0), DOWN, buff=0.15)
            f = T(imf, 24, col).next_to(n, DOWN, buff=0.1)
            self.play(GrowFromEdge(bar, DOWN), FadeIn(v), FadeIn(n), FadeIn(f), run_time=0.9)
            if i == 0:
                self.caption("Nonpolar CH₄: only weak dispersion forces.", wait=0.6)
            elif i == 1:
                self.caption("Polar H₂S adds dipole-dipole attraction.", wait=0.6)
        self.caption("Water's hydrogen bonds: highest boiling point.", wait=1.2)
        self.caption("Stronger IMFs → more energy to separate → higher bp.", wait=1.4)
        self.ending("What is the strongest IMF in each substance you compare?")
