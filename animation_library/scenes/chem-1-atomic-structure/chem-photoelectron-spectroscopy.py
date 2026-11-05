import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-photoelectron-spectroscopy",
    "title": "Reading a photoelectron spectrum (PES)",
    "courses": ["AP Chemistry"],
    "unit": "Chem 1: Atomic Structure and Properties",
    "ced_topics": ["1.5", "1.6"],
    "concept": "In a photoelectron spectrum each peak is one subshell: its position is the binding energy (farther left = held more tightly, closer to the nucleus) and its height is proportional to the number of electrons in it",
    "description": "The PES of sodium is built peak by peak on an axis whose binding energy increases to the left: 1s (104 MJ/mol, 2 electrons), 2s (6.84, 2), 2p (3.67, 6, three times as tall) and 3s (0.50, 1); the electron configuration 1s² 2s² 2p⁶ 3s¹ is written as each peak appears, and the small 3s peak is marked as the easiest electron to remove.",
    "tags": ["photoelectron spectroscopy", "PES", "binding energy", "peak height", "electron configuration", "subshells", "core electrons", "valence electrons", "ionization energy", "sodium PES"],
    "aliases": ["how to read a PES graph", "what do the peaks in photoelectron spectroscopy mean", "which element is this PES spectrum"],
    "example": "sodium: 1s 104, 2s 6.84, 2p 3.67, 3s 0.50 MJ/mol; heights 2 : 2 : 6 : 1",
}


class ChemPhotoelectronSpectroscopy(BoardScene):
    def construct(self):
        self.title("Photoelectron spectroscopy")
        y0 = -1.55
        axis = Arrow([6.4, y0, 0], [-6.5, y0, 0], buff=0, color=GREY_B, stroke_width=3,
                     max_tip_length_to_length_ratio=0.03)
        brk = VGroup(*[Line([-2.65 + d, y0 - 0.18, 0], [-2.45 + d, y0 + 0.18, 0], color=GREY_B, stroke_width=3)
                       for d in (0, 0.18)])
        brk_bg = Rectangle(width=0.32, height=0.1, stroke_width=0, fill_color=BOARD, fill_opacity=1).move_to([-2.46, y0, 0])
        alab = T("← binding energy increases (MJ/mol)", 26, GREY_A).move_to([0, y0 - 0.85, 0])
        self.play(GrowArrow(axis), run_time=0.8)
        self.add(brk_bg)
        self.play(Create(brk), FadeIn(alab), run_time=0.6)
        self.caption("Light knocks electrons out of sodium atoms.", wait=0.6)

        peaks = [("1s", "104", -4.7, 2, C3), ("2s", "6.84", -0.3, 2, C1), ("2p", "3.67", 1.6, 6, C1), ("3s", "0.50", 4.7, 1, C2)]
        cols = [C3, C1, C1, C2]
        conf = [T("Na:", MID)] + [T(s, MID, cols[i]) for i, s in enumerate(("1s²", "2s²", "2p⁶", "3s¹"))]
        confrow = row(*conf, buff=0.25).move_to([-3.3, 2.45, 0])
        self.play(Write(confrow[0]), run_time=0.5)
        bars = VGroup()
        for i, (name, be, x, n, col) in enumerate(peaks):
            bar = Rectangle(width=0.6, height=0.6 * n, stroke_color=col, stroke_width=3, fill_color=col, fill_opacity=0.5)
            bar.move_to([x, y0 + 0.3 * n, 0])
            lab = T(name, MID, col).next_to(bar, UP, buff=0.12)
            num = T(be, 22, GREY_A).next_to([x, y0, 0], DOWN, buff=0.15)
            cnt = T(str(n), 26, CHALK).move_to(bar)
            bars.add(VGroup(bar, lab, num, cnt))
            self.play(GrowFromEdge(bar, DOWN), FadeIn(lab), FadeIn(num), Write(confrow[i + 1]), run_time=0.8)
            self.add(cnt)
        self.caption("Peak height = number of electrons in that subshell.", wait=1.4)
        self.play(Indicate(bars[2][0], color=HI, scale_factor=1.08), run_time=1)
        self.caption("2p is three times as tall as 2s: 6 electrons vs 2.", wait=1.2)
        arr = Arrow([6.3, 0.75, 0], [2.4, 0.75, 0], buff=0, color=C3, stroke_width=5)
        arr_t = VGroup(T("closer to nucleus,", 26, C3), T("held tighter", 26, C3)).arrange(DOWN, buff=0.08)
        arr_t.next_to(arr, UP, buff=0.12)
        self.play(GrowArrow(arr), FadeIn(arr_t), run_time=1)
        self.caption("Farther left = more energy needed to remove it.", wait=1.3)
        ring = Circle(radius=0.75, color=HI, stroke_width=5).move_to(bars[3][0])
        self.play(Create(ring))
        self.caption("Na's one 3s electron is the easiest to remove.", wait=1.4)
        self.ending("Which peak in your spectrum is the valence shell?")
