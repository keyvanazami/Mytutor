import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-gibbs-free-energy",
    "title": "Gibbs free energy: when is a reaction favorable?",
    "courses": ["AP Chemistry"],
    "unit": "Chem 9: Thermodynamics and Electrochemistry",
    "ced_topics": ["9.3"],
    "concept": "ΔG° = ΔH° − TΔS°; a process is thermodynamically favorable when ΔG° < 0, so the signs of ΔH° and ΔS° decide whether it is favorable at all temperatures, none, only low T or only high T",
    "description": "ΔG° is graphed against temperature for CaCO₃ → CaO + CO₂ (ΔH° = +178 kJ/mol, ΔS° = +161 J/(mol·K)): a dot slides down the line from +178 kJ/mol, through ΔG° = +130 at 298 K, crossing zero at T = 178000/161 ≈ 1110 K into the shaded favorable region; then a four-row sign table (−,+ always; +,− never; −,− low T; +,+ high T) appears with the CaCO₃ row highlighted.",
    "tags": ["gibbs free energy", "delta G = delta H - T delta S", "thermodynamically favorable", "spontaneous", "entropy", "enthalpy", "temperature dependence", "crossover temperature", "sign table", "CaCO3 decomposition"],
    "aliases": ["when is a reaction thermodynamically favorable", "at what temperature does the reaction become favorable", "what do the signs of delta H and delta S tell me"],
    "example": "CaCO₃ → CaO + CO₂: ΔH° = +178 kJ/mol, ΔS° = +161 J/(mol·K), favorable above ≈ 1110 K",
}


class ChemGibbsFreeEnergy(BoardScene):
    def construct(self):
        self.title("Gibbs free energy")
        ax, ex = board_axes((0, 2000, 500), (-150, 200, 50), x_len=6.2, y_len=4.6, x_label="T (K)", y_label="ΔG°", size=18)
        VGroup(ax, ex).move_to([-3.1, 0.15, 0])
        self.play(Create(ax), FadeIn(ex), run_time=0.9)
        f = lambda t: 178 - 0.161 * t  # noqa: E731
        fav = Rectangle(width=ax.c2p(2000, 0)[0] - ax.c2p(0, 0)[0], height=ax.c2p(0, 0)[1] - ax.c2p(0, -150)[1],
                        stroke_width=0, fill_color=C2, fill_opacity=0.15).next_to(ax.c2p(0, 0), DR, buff=0)
        favl = T("ΔG° < 0: favorable", 24, C2).move_to(ax.c2p(500, -110))
        self.play(FadeIn(fav), FadeIn(favl))
        eq = T("ΔG° = ΔH° − TΔS°", BIG, HI).move_to([3.8, 2.45, 0])
        self.play(Write(eq))
        self.caption("Favorable when ΔG° is negative.", wait=0.5)
        info = VGroup(T("CaCO₃ → CaO + CO₂", 28, CHALK), T("ΔH° = +178 kJ/mol", 28, C3), T("ΔS° = +161 J/(mol·K)", 28, C1)
                      ).arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to([3.8, 1.25, 0])
        self.play(FadeIn(info))
        t = ValueTracker(0)
        line = always_redraw(lambda: ax.plot(f, x_range=[0, max(t.get_value(), 1)], color=C3, stroke_width=4))
        dot = always_redraw(lambda: Dot(ax.c2p(t.get_value(), f(t.get_value())), radius=0.1, color=HI))
        self.add(line, dot)
        self.caption("At low T the +ΔH° wins: ΔG° > 0, not favorable.", wait=0.2)
        self.play(t.animate.set_value(298), run_time=0.8)
        r = T("298 K: ΔG° = +130", 24, HI).next_to(dot, UR, buff=0.08)
        self.play(FadeIn(r))
        self.play(t.animate.set_value(1106), run_time=1.6, rate_func=linear)
        cross = T("≈ 1110 K", 26, HI).next_to(ax.c2p(1106, 0), UR, buff=0.12)
        self.play(Flash(ax.c2p(1106, 0), color=HI), FadeIn(cross))
        self.caption("Crossover: T = ΔH°/ΔS° = 178000/161 ≈ 1110 K.", wait=0.6)
        self.play(t.animate.set_value(2000), run_time=1.2, rate_func=linear)
        self.caption("Above it, −TΔS° wins and ΔG° < 0.", wait=0.6)
        rows = [["ΔH°", "ΔS°", "favorable"], ["−", "+", "always"], ["+", "−", "never"], ["−", "−", "low T"], ["+", "+", "high T"]]
        tab, cells = grid_table(rows, size=28, row_height=0.52)
        tab.move_to([3.8, -1.05, 0])
        self.play(FadeOut(info), FadeIn(tab), run_time=0.8)
        hl = SurroundingRectangle(VGroup(*cells[4]), color=C3, buff=0.06, stroke_width=4)
        self.play(Create(hl))
        self.caption("The signs of ΔH° and ΔS° decide when.", wait=1.4)
        self.ending("What are the signs of ΔH° and ΔS° in your reaction?")
