import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-bond-potential-energy",
    "title": "Potential energy vs. distance: why a bond forms",
    "courses": ["AP Chemistry"],
    "unit": "Chem 2: Compound Structure and Properties",
    "ced_topics": ["2.2"],
    "concept": "As two atoms approach, attraction between each nucleus and the other's electrons lowers the potential energy until nuclear repulsion takes over; the minimum of the curve gives the bond length and its depth the bond energy",
    "description": "Two hydrogen atoms slide together while a dot traces the potential energy curve: far apart the energy is about zero, it falls as they attract, bottoms out at 74 pm and −436 kJ/mol (bond length and bond energy), then shoots up when they are pushed closer and the nuclei repel; the atoms settle back at 74 pm.",
    "tags": ["potential energy curve", "bond length", "bond energy", "internuclear distance", "covalent bond", "attraction and repulsion", "H2 bond", "energy well", "intramolecular force", "Morse curve"],
    "aliases": ["how to read a potential energy vs distance graph", "where is the bond length on the graph", "why do atoms form bonds"],
    "example": "H₂: minimum at 74 pm, depth 436 kJ/mol",
}

DE, RE, A = 436.0, 74.0, 0.0194


def pe(r):
    return DE * ((1 - np.exp(-A * (r - RE))) ** 2 - 1)


class ChemBondPotentialEnergy(BoardScene):
    def construct(self):
        self.title("Potential energy and bonding")
        ax = Axes(x_range=[0, 300, 50], y_range=[-500, 400, 100], x_length=7.0, y_length=4.9,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.18,
                               "include_ticks": False})
        ax.move_to([-2.7, 0.05, 0])
        ylab = T("potential energy", 24, GREY_A).next_to(ax.y_axis.get_end(), RIGHT, buff=0.15)
        xlab = T("distance (pm)", 24, GREY_A).next_to(ax.x_axis.get_end(), UP, buff=0.15).shift(LEFT * 0.7)
        zero = T("0", 24, GREY_A).next_to(ax.c2p(0, 0), LEFT, buff=0.12)
        curve = ax.plot(pe, x_range=[31, 300], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(ylab), FadeIn(xlab), FadeIn(zero), run_time=0.9)

        r = ValueTracker(300)
        cx, cy = 4.4, 1.7
        def pair():
            d = r.get_value() * 0.009
            a1 = atom("H", C2, 0.42, size=30).move_to([cx - d / 2, cy, 0])
            a2 = atom("H", C2, 0.42, size=30).move_to([cx + d / 2, cy, 0])
            return VGroup(a1, a2)
        atoms = always_redraw(pair)
        rd = always_redraw(lambda: T(f"r = {r.get_value():.0f} pm", MID, CHALK).move_to([cx, 0.65, 0]))
        dot = always_redraw(lambda: Dot(ax.c2p(r.get_value(), pe(r.get_value())), radius=0.11, color=HI))
        self.play(FadeIn(atoms), FadeIn(rd), FadeIn(dot))
        self.caption("Far apart: no interaction, energy ≈ 0.", wait=0.6)
        self.play(Create(curve), r.animate.set_value(110), run_time=2.4, rate_func=linear)
        self.caption("Closer: each nucleus attracts the other's electron.", wait=0.4)
        self.play(r.animate.set_value(74), run_time=1.0)
        self.play(r.animate.set_value(36), run_time=1.4)
        self.caption("Too close: the nuclei repel, energy shoots up.", wait=0.4)
        self.play(r.animate.set_value(74), run_time=1.2)
        g1 = DashedLine(ax.c2p(74, pe(74)), ax.c2p(74, -500), color=C3, stroke_width=3)
        g2 = DashedLine(ax.c2p(74, pe(74)), ax.c2p(0, -436), color=C3, stroke_width=3)
        l1 = T("74 pm", 26, C3).next_to(ax.c2p(74, -500), DOWN, buff=0.1)
        l2 = T("−436", 26, C3).next_to(ax.c2p(0, -436), LEFT, buff=0.1)
        self.play(Create(g1), Create(g2), FadeIn(l1), FadeIn(l2))
        panel = side_panel(T("bond length = 74 pm", MID, C3), T("bond energy = 436 kJ/mol", MID, C3),
                           center_x=4.4, width=4.4, top=-0.1, buff=0.3)
        self.play(Write(panel), run_time=1.2)
        self.caption("The bottom of the well is the bond.", wait=1.6)
        self.ending("Where is the minimum on your curve, and how deep?")
