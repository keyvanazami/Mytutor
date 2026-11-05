import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-buffer-action",
    "title": "How a buffer resists pH change",
    "courses": ["AP Chemistry"],
    "unit": "Chem 8: Acids and Bases",
    "ced_topics": ["8.8", "8.9"],
    "concept": "A buffer holds a weak acid and its conjugate base; added H⁺ is consumed by A⁻ (and added OH⁻ by HA), so the ratio [A⁻]/[HA] and the pH (Henderson-Hasselbalch) change only slightly",
    "description": "Bars show 0.100 mol HA and 0.100 mol A⁻ (acetic acid, pKa 4.74) in 1.0 L; 0.010 mol H⁺ drops in and A⁻ converts it to HA, so the bars shift to 0.090 and 0.110; a pH strip for the buffer moves only from 4.74 to 4.65 (pH = 4.74 + log(0.090/0.110)), while a strip for 1.0 L of pure water given the same acid drops from 7.00 to 2.00.",
    "tags": ["buffer", "henderson-hasselbalch", "conjugate base", "weak acid", "buffer resists pH change", "adding strong acid to buffer", "pKa", "acetic acid acetate", "buffer ratio", "pH change"],
    "aliases": ["how does a buffer work", "what happens when acid is added to a buffer", "how to use the henderson hasselbalch equation"],
    "example": "0.100 mol HA + 0.100 mol A⁻ (pKa 4.74) + 0.010 mol H⁺ → pH 4.74 → 4.65; water 7.00 → 2.00",
}


class ChemBufferAction(BoardScene):
    def construct(self):
        self.title("Buffers")
        base, sc = -1.8, 18.0
        x = ValueTracker(0.0)
        def bars():
            ha, a = 0.100 + x.get_value(), 0.100 - x.get_value()
            g = VGroup()
            for xi, v, col, nm in ((-5.6, ha, C1, "HA"), (-4.1, a, C2, "A⁻")):
                r = Rectangle(width=1.0, height=v * sc, stroke_color=col, stroke_width=3, fill_color=col,
                              fill_opacity=0.5).move_to([xi, base + v * sc / 2, 0])
                g.add(r, T(f"{v:.3f}", 24, col).next_to(r, UP, buff=0.08), T(nm, MID, col).move_to([xi, base - 0.35, 0]))
            return g
        b = always_redraw(bars)
        self.play(FadeIn(b))
        self.caption("Buffer: 0.100 mol HA + 0.100 mol A⁻ (pKa 4.74).", wait=0.6)

        def strip(xc, label, col):
            ln = Line([xc, -2.0, 0], [xc, 2.2, 0], color=GREY_B, stroke_width=3)
            ticks = VGroup(*[T(str(v), 20, GREY_A).next_to([xc, -2.0 + v * 0.3, 0], LEFT, buff=0.1) for v in (0, 7, 14)])
            lab = T(label, 26, col).next_to(ln, UP, buff=0.12)
            return VGroup(ln, ticks, lab)
        s1, s2 = strip(-1.6, "buffer", C2), strip(0.6, "water", BLUE_B)
        pb, pw = ValueTracker(4.74), ValueTracker(7.00)
        m1 = always_redraw(lambda: VGroup(Triangle(color=C2, fill_opacity=1).scale(0.14).rotate(-PI / 2)
                                          .move_to([-1.35, -2.0 + 0.3 * pb.get_value(), 0]),
                                          T(f"{pb.get_value():.2f}", 26, C2).move_to([-0.75, -2.0 + 0.3 * pb.get_value(), 0])))
        m2 = always_redraw(lambda: VGroup(Triangle(color=BLUE_B, fill_opacity=1).scale(0.14).rotate(-PI / 2)
                                          .move_to([0.85, -2.0 + 0.3 * pw.get_value(), 0]),
                                          T(f"{pw.get_value():.2f}", 26, BLUE_B).move_to([1.45, -2.0 + 0.3 * pw.get_value(), 0])))
        self.play(FadeIn(s1), FadeIn(m1), run_time=0.7)
        hs = VGroup(*[Dot([-4.4 + 0.3 * i, 2.4, 0], radius=0.09, color=C3) for i in range(3)])
        hl = T("+ 0.010 mol H⁺", 26, C3).move_to([-4.85, 2.0, 0])
        self.play(FadeIn(hs), FadeIn(hl))
        self.play(hs.animate.move_to([-4.1, base + 1.6, 0]).scale(0.6), run_time=0.8)
        rx = T("A⁻ + H⁺ → HA", MID, C3).move_to([-4.85, 2.45, 0])
        self.play(FadeOut(hs), FadeOut(hl), FadeIn(rx), x.animate.set_value(0.010), pb.animate.set_value(4.65), run_time=1.6)
        self.caption("A⁻ grabs the added H⁺ and becomes HA.", wait=0.8)
        hh = side_panel(T("pH = pKa + log([A⁻]/[HA])", 28, CHALK), T("= 4.74 + log(0.090/0.110)", 28, CHALK),
                        T("= 4.65", BIG, C2), center_x=4.4, width=4.3, top=1.6, buff=0.25)
        self.play(Write(hh), run_time=1.6)
        self.caption("The ratio barely changes: pH 4.74 → 4.65.", wait=0.8)
        self.play(FadeIn(s2), FadeIn(m2), run_time=0.6)
        self.play(pw.animate.set_value(2.00), run_time=1.4)
        self.caption("Same H⁺ in 1 L of water: pH 7.00 → 2.00.", wait=1.4)
        self.ending("Which buffer part reacts with what you add?")
