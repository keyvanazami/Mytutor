import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-ice-table",
    "title": "ICE tables: finding equilibrium concentrations",
    "courses": ["AP Chemistry"],
    "unit": "Chem 7: Equilibrium",
    "ced_topics": ["7.4", "7.7"],
    "concept": "An ICE table tracks Initial concentrations, the Change written with the coefficients times x, and Equilibrium expressions that are substituted into K to solve for x",
    "description": "For H₂ + I₂ ⇌ 2 HI with K = 64 and 1.00 M of each reactant, an ICE table fills row by row: I = 1.00, 1.00, 0; C = −x, −x, +2x; E = 1.00 − x, 1.00 − x, 2x; K = (2x)²/(1.00 − x)² = 64 is square-rooted to 2x/(1.00 − x) = 8, giving x = 0.80, and bar heights on the right shift from the initial to the equilibrium values 0.20, 0.20 and 1.60 M.",
    "tags": ["ICE table", "equilibrium concentrations", "initial change equilibrium", "solve for x", "equilibrium constant expression", "K calculation", "H2 + I2 2HI", "stoichiometric coefficients in change row", "perfect square", "RICE table"],
    "aliases": ["how do I set up an ICE table", "why is the change 2x", "how to find equilibrium concentrations from K"],
    "example": "H₂ + I₂ ⇌ 2 HI, K = 64, start 1.00 M H₂ and I₂ → x = 0.80: 0.20, 0.20, 1.60 M",
}


class ChemIceTable(BoardScene):
    def construct(self):
        self.title("ICE tables")
        eq = T("H₂ + I₂ ⇌ 2 HI      K = 64", MID, HI).move_to([0, 2.5, 0])
        self.play(Write(eq))
        rows = [["", "[H₂]", "[I₂]", "[HI]"], ["I", "1.00", "1.00", "0"], ["C", "−x", "−x", "+2x"],
                ["E", "1.00 − x", "1.00 − x", "2x"]]
        tab, cells = grid_table(rows, size=30, row_height=0.68, col_width=1.5)
        tab.move_to([-2.7, 0.6, 0])
        lines, txt = tab
        self.play(Create(lines), *[FadeIn(c) for c in cells[0]], run_time=0.8)
        base = -1.9
        sc = 1.4
        xs = [2.9, 4.2, 5.5]
        cols = [GREY_B, PURPLE_B, C3]
        names = ["H₂", "I₂", "HI"]
        vals = ValueTracker(0.0)
        def bars():
            x = vals.get_value()
            hs = [1.00 - x, 1.00 - x, 2 * x]
            g = VGroup()
            for xi, h, col in zip(xs, hs, cols):
                r = Rectangle(width=0.8, height=max(h * sc, 0.01), stroke_color=col, stroke_width=3, fill_color=col,
                              fill_opacity=0.5).move_to([xi, base + h * sc / 2, 0])
                g.add(r, T(f"{h:.2f}", 24, col).next_to(r, UP, buff=0.08))
            return g
        b = always_redraw(bars)
        bl = VGroup(*[T(n, 28, c).move_to([x, base - 0.3, 0]) for x, n, c in zip(xs, names, cols)])
        self.play(*[FadeIn(c) for c in cells[1]], FadeIn(b), FadeIn(bl))
        self.caption("I: start with 1.00 M H₂ and I₂, no HI.", wait=0.6)
        self.play(*[FadeIn(c, shift=DOWN * 0.2) for c in cells[2]])
        self.play(Indicate(cells[2][3], color=HI), Indicate(eq, color=HI))
        self.caption("C: use the coefficients: −x, −x, +2x.", wait=0.6)
        self.play(*[FadeIn(c, shift=DOWN * 0.2) for c in cells[3]])
        s1 = T("(2x)² ÷ (1.00 − x)² = 64", MID, CHALK).move_to([-2.7, -1.3, 0])
        s2 = T("2x ÷ (1.00 − x) = 8  →  x = 0.80", MID, HI).move_to([-2.7, -2.0, 0])
        fit_width(s2, 6.4)
        self.play(Write(s1))
        self.caption("E: put the equilibrium row into K.", wait=0.4)
        self.play(Write(s2))
        self.caption("Square root both sides, then solve: x = 0.80.", wait=0.4)
        new = [T(v, 30, HI).move_to(cells[3][i + 1]) for i, v in enumerate(("0.20", "0.20", "1.60"))]
        self.play(*[Transform(cells[3][i + 1], new[i]) for i in range(3)], vals.animate.set_value(0.80), run_time=2.0)
        self.caption("Equilibrium: 0.20 M H₂, 0.20 M I₂, 1.60 M HI.", wait=1.4)
        self.ending("What are the coefficients for your C row?")
