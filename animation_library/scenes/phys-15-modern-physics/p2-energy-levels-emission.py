import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-energy-levels-emission",
    "title": "Energy levels and emission spectra of hydrogen",
    "courses": ["AP Physics 2"],
    "unit": "Phys 15: Modern Physics",
    "ced_topics": ["15.2", "15.3"],
    "concept": "An atom's electron can only have certain energies; when it drops between levels it emits one photon with exactly the energy difference, E = hf = hc/λ, so each element shows its own set of spectral lines (absorption works the same way in reverse)",
    "description": "Hydrogen's levels n = 1 to 4 (−13.6, −3.40, −1.51, −0.85 eV) are drawn as lines. The electron drops from n = 3 to n = 2 and a photon of 1.89 eV flies to a spectrum strip, lighting a red line at 656 nm (λ = 1240 eV·nm / 1.89 eV). A drop from 4 to 2 gives 2.55 eV and a blue-green line at 486 nm, and a drop from 2 to 1 gives 10.2 eV at 122 nm, in the ultraviolet off the visible strip.",
    "tags": ["energy levels", "Bohr model", "emission spectrum", "absorption spectrum", "photon emitted", "hydrogen spectrum", "E = hf = hc/λ", "electron transition", "spectral lines", "1240 eV nm"],
    "aliases": ["how do I find the wavelength of the emitted photon", "why do atoms have line spectra", "what happens when an electron drops a level"],
    "example": "hydrogen: 3 → 2 gives 1.89 eV, 656 nm; 4 → 2 gives 2.55 eV, 486 nm; 2 → 1 gives 10.2 eV, 122 nm",
}

LEV = {1: -13.6, 2: -3.40, 3: -1.51, 4: -0.85}


def ly(E):
    return -2.4 + 4.9 * (1 - np.sqrt(-E / 13.6))


class P2EnergyLevelsEmission(BoardScene):
    def construct(self):
        self.title("Energy levels and spectra")
        xa, xb = -5.0, -2.2
        lines = VGroup()
        for n, E in LEV.items():
            y = ly(E)
            lines.add(VGroup(Line([xa, y, 0], [xb, y, 0], color=C1, stroke_width=4),
                             T(f"n={n}", 20, C1).next_to([xa, y, 0], LEFT, buff=0.12),
                             T(f"{E:.2f} eV", 20, GREY_A).next_to([xb, y, 0], RIGHT, buff=0.12)))
        nts = T("(not to scale)", 20, GREY_B).move_to([(xa + xb) / 2, 2.55, 0])
        self.play(LaggedStart(*[Create(l) for l in lines], lag_ratio=0.15), FadeIn(nts), run_time=1.2)
        self.caption("Hydrogen's electron can only have these energies.", wait=1.0)
        # spectrum strip 400-700 nm
        sx0, sx1, sy = 0.9, 6.3, -0.8
        nm2x = lambda nm: sx0 + (nm - 400) / 300 * (sx1 - sx0)
        strip = Rectangle(width=sx1 - sx0, height=0.8, stroke_color=GREY_A, stroke_width=2).set_fill(BLACK, 0.5).move_to([(sx0 + sx1) / 2, sy, 0])
        tl = VGroup(*[T(str(v), 20, GREY_A).next_to([nm2x(v), sy - 0.4, 0], DOWN, buff=0.1) for v in (400, 500, 600, 700)])
        sl = T("visible spectrum (nm)", 22, GREY_A).next_to(strip, UP, buff=0.15)
        frm = side_panel(T("E = E_initial − E_final", 24, HI), T("λ = 1240 eV·nm / E", 24, HI), center_x=3.6, width=5.2, top=2.6, buff=0.2)
        self.play(FadeIn(strip), FadeIn(tl), FadeIn(sl), FadeIn(frm), run_time=0.8)
        e = Dot([xa + 1.4, ly(LEV[3]), 0], radius=0.13, color=HI)
        self.play(FadeIn(e))

        def drop(n1, n2, col, nm, cap, xoff):
            x = xa + xoff
            e.move_to([x, ly(LEV[n1]), 0])
            self.add(e)
            dn = Arrow([x, ly(LEV[n1]), 0], [x, ly(LEV[n2]), 0], buff=0.05, color=col, stroke_width=4, max_tip_length_to_length_ratio=0.15)
            self.play(e.animate.move_to([x, ly(LEV[n2]), 0]), GrowArrow(dn), run_time=0.8)
            start = np.array([x + 0.2, ly(LEV[n2]) + 0.15, 0])
            end = np.array([nm2x(nm) if nm >= 400 else sx0 - 0.4, sy, 0])
            ph = ParametricFunction(lambda t: np.array([t, 0.12 * np.sin(t * 20), 0]), t_range=[0, 0.8], color=col, stroke_width=4).move_to(start)
            self.play(ph.animate.move_to(end), run_time=1.0)
            self.remove(ph)
            if nm >= 400:
                ln = Line([end[0], sy - 0.38, 0], [end[0], sy + 0.38, 0], color=col, stroke_width=7)
                lab = T(f"{nm} nm", 22, col).next_to(ln, DOWN, buff=0.5)
                self.play(Create(ln), FadeIn(lab), run_time=0.4)
            else:
                lab = T("122 nm (UV)", 22, col).move_to([sx0 + 0.6, sy - 1.6, 0])
                self.play(FadeIn(lab), run_time=0.4)
            self.caption(cap, color=col, wait=1.2)
            return dn
        drop(3, 2, RED, 656, "3 → 2: 3.40 − 1.51 = 1.89 eV, so λ = 656 nm.", 1.4)
        drop(4, 2, TEAL_B, 486, "4 → 2: 2.55 eV, so λ = 486 nm (blue-green).", 1.9)
        drop(2, 1, PURPLE_A, 122, "2 → 1: 10.2 eV, so λ = 122 nm, ultraviolet.", 0.6)
        self.caption("Absorption uses exactly the same energy gaps.", wait=1.4)
        self.ending("Which two levels does your transition connect?")
