import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-periodic-trends",
    "title": "Periodic trends: atomic radius and ionization energy",
    "courses": ["AP Chemistry"],
    "unit": "Chem 1: Atomic Structure and Properties",
    "ced_topics": ["1.7"],
    "concept": "Across a period the nuclear charge grows while the valence shell stays the same, so atoms shrink and ionization energy rises; down a group each new shell is farther out and shielded by inner electrons, so atoms grow and ionization energy falls (Coulomb's law)",
    "description": "Period 2 atoms Li to F are drawn with 3+ to 9+ nuclei and 1 to 7 valence electrons on one shell that shrinks from 152 pm to 72 pm, with first ionization energies 520 to 1681 kJ/mol beneath; then Li, Na and K are drawn with 2, 3 and 4 shells, growing larger as ionization energy drops from 520 to 496 to 419 kJ/mol.",
    "tags": ["periodic trends", "atomic radius", "ionization energy", "effective nuclear charge", "shielding", "coulomb's law", "across a period", "down a group", "electronegativity trend", "core electrons"],
    "aliases": ["why do atoms get smaller across a period", "why does ionization energy decrease down a group", "which atom is bigger"],
    "example": "period 2: Li 152 pm → F 72 pm; IE 520 → 1681 kJ/mol; group 1: Li 520, Na 496, K 419 kJ/mol",
}


def shell_atom(sym, protons, n_val, r_out, shells=1, color=C1):
    """Nucleus + concentric shells; valence electrons as dots on the outer shell."""
    g = VGroup()
    for k in range(1, shells + 1):
        r = r_out * k / shells
        g.add(Circle(radius=r, color=color if k == shells else GREY_C, stroke_width=3 if k == shells else 2))
    g[-1].set_fill(color, 0.15)
    nuc = Circle(radius=0.17, color=C3, stroke_width=0).set_fill(C3, 1)
    g.add(nuc)
    for i in range(n_val):
        a = PI / 2 - i * TAU / max(n_val, 1)
        g.add(Dot(r_out * np.array([np.cos(a), np.sin(a), 0]), radius=0.07, color=CHALK))
    sym_t = T(sym, MID, HI)
    chg = T(f"+{protons}", 26, C3)
    return g, sym_t, chg


class ChemPeriodicTrends(BoardScene):
    def construct(self):
        self.title("Periodic trends")
        data = [("Li", 3, 1, 152, 520), ("Be", 4, 2, 112, 899), ("B", 5, 3, 85, 801), ("C", 6, 4, 77, 1086),
                ("N", 7, 5, 75, 1402), ("O", 8, 6, 73, 1314), ("F", 9, 7, 72, 1681)]
        atoms, syms, ies, chs, start = VGroup(), VGroup(), VGroup(), VGroup(), []
        for i, (s, z, nv, r, ie) in enumerate(data):
            x = -5.4 + i * 1.8
            g, st, ch = shell_atom(s, z, nv, 0.0048 * r)
            g.move_to([x, 0.75, 0])
            st.move_to([x, 2.15, 0])
            ch.move_to([x, -0.25, 0])
            atoms.add(g)
            chs.add(ch)
            s0, _, _ = shell_atom(s, z, nv, 0.0048 * 152)
            start.append(s0.move_to([x, 0.75, 0]))
            syms.add(st)
            ies.add(T(str(ie), 26, C2).move_to([x, -0.85, 0]))
        self.play(FadeIn(syms), FadeIn(chs), LaggedStart(*[FadeIn(s) for s in start], lag_ratio=0.1), run_time=1.2)
        self.caption("Across period 2: more protons, same shell.", wait=0.6)
        self.play(*[Transform(s, a) for s, a in zip(start, atoms)], run_time=1.8)
        self.caption("Stronger pull on the same shell: smaller atoms.", wait=1.0)
        iel = T("1st ionization energy (kJ/mol)", 26, C2).move_to([0, -1.4, 0])
        self.play(LaggedStart(*[FadeIn(t, shift=UP * 0.2) for t in ies], lag_ratio=0.12), FadeIn(iel), run_time=1.2)
        tr = Arrow([-5.6, -1.95, 0], [5.6, -1.95, 0], buff=0, color=HI, stroke_width=5)
        trl = T("radius ↓   ionization energy ↑", 26, HI).next_to(tr, DOWN, buff=0.08)
        self.play(GrowArrow(tr), FadeIn(trl))
        self.caption("Harder to pull an electron off: IE rises.", wait=1.2)

        self.play(*[FadeOut(m) for m in [*start, syms, chs, ies, iel, tr, trl]], run_time=0.6)
        grp = [("Li", 3, 152, 520, 2), ("Na", 11, 186, 496, 3), ("K", 19, 227, 419, 4)]
        col = VGroup()
        for i, (s, z, r, ie, n) in enumerate(grp):
            x = -3.8 + i * 3.8
            g, st, ch = shell_atom(s, z, 1, 0.0048 * r, shells=n, color=C2)
            g.move_to([x, 0.6, 0])
            st.next_to(g, UP, buff=0.2)
            ch.move_to([x, 0.6, 0]).set_opacity(0)
            lab = T(f"{n} shells", 26, GREY_A).move_to([x, -0.95, 0])
            iet = T(f"IE {ie}", 26, C2).move_to([x, -1.45, 0])
            col.add(VGroup(g, st, ch, lab, iet))
        for c in col:
            self.play(GrowFromCenter(c[0]), FadeIn(c[1]), FadeIn(c[2]), FadeIn(c[3]), run_time=0.7)
        self.caption("Down a group: each new shell is farther out.", wait=0.6)
        self.play(LaggedStart(*[FadeIn(c[4], shift=UP * 0.2) for c in col], lag_ratio=0.2), run_time=1)
        tr2 = Arrow([-5.2, -1.95, 0], [5.2, -1.95, 0], buff=0, color=HI, stroke_width=5)
        tr2l = T("radius ↑   ionization energy ↓", 26, HI).next_to(tr2, DOWN, buff=0.08)
        self.play(GrowArrow(tr2), FadeIn(tr2l))
        self.caption("Inner electrons shield it: bigger atom, lower IE.", wait=1.5)
        self.ending("Is your comparison across a period or down a group?")
