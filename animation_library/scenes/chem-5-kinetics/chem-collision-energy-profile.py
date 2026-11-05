import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-collision-energy-profile",
    "title": "Collision model and the reaction energy profile",
    "courses": ["AP Chemistry"],
    "unit": "Chem 5: Kinetics",
    "ced_topics": ["5.5", "5.6"],
    "concept": "A collision leads to reaction only if the particles have at least the activation energy and the right orientation; on an energy profile Ea is the climb from reactants to the transition state and ΔH is products minus reactants",
    "description": "On an energy profile with reactants at 0, a transition state at 80 kJ/mol and products at −50 kJ/mol, a ball with too little energy rolls partway up the hill and back (no reaction); a second ball with enough energy crosses the peak into the products; Ea = 80 kJ/mol and ΔH = −50 kJ/mol are marked with arrows.",
    "tags": ["collision theory", "activation energy", "reaction energy profile", "transition state", "activated complex", "exothermic reaction", "enthalpy change", "orientation of collisions", "effective collisions", "potential energy diagram"],
    "aliases": ["why don't all collisions cause a reaction", "how to read an energy diagram", "where is the activation energy on the graph"],
    "example": "Ea = 80 kJ/mol, ΔH = −50 kJ/mol (exothermic)",
}


def E(x):
    if x <= 1:
        return 0.0
    if x <= 4:
        return 40 * (1 - np.cos(PI * (x - 1) / 3))
    if x <= 7:
        return 80 - 65 * (1 - np.cos(PI * (x - 4) / 3))
    return -50.0


class ChemCollisionEnergyProfile(BoardScene):
    def construct(self):
        self.title("Activation energy")
        ax = Axes(x_range=[0, 8, 1], y_range=[0, 200, 20], x_length=8.0, y_length=4.9,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.18,
                               "include_ticks": False})
        ax.move_to([-1.9, 0.1, 0])
        P = lambda x, e: ax.c2p(x, e + 80)  # noqa: E731
        yl = T("potential energy", 24, GREY_A).next_to(ax.y_axis.get_end(), RIGHT, buff=0.15)
        xl = T("reaction progress →", 24, GREY_A).next_to(ax.x_axis, DOWN, buff=0.12).align_to(ax.x_axis, RIGHT)
        curve = ax.plot(lambda v: E(v) + 80, x_range=[0, 8, 0.02], color=C1, stroke_width=5)
        self.play(Create(ax), FadeIn(yl), FadeIn(xl), run_time=0.8)
        self.play(Create(curve), run_time=1.4)
        rl = T("reactants", 26, CHALK).next_to(P(0.5, 0), UP, buff=0.15)
        pl = T("products", 26, CHALK).next_to(P(7.4, -50), DOWN, buff=0.15)
        self.play(FadeIn(rl), FadeIn(pl))
        self.caption("Reactants must climb an energy hill to react.", wait=0.6)

        x = ValueTracker(0.3)
        def ball(col):
            return always_redraw(lambda: Dot(P(x.get_value(), E(x.get_value())) + UP * 0.2, radius=0.18, color=col))
        b1 = ball(C3)
        self.add(b1)
        self.play(x.animate.set_value(2.9), run_time=1.3, rate_func=rate_functions.ease_out_quad)
        self.play(x.animate.set_value(0.3), run_time=1.1, rate_func=rate_functions.ease_in_quad)
        self.caption("Too little energy: it rolls back. No reaction.", wait=0.6)
        self.remove(b1)
        x.set_value(0.3)
        b2 = ball(C2)
        self.add(b2)
        self.play(x.animate.set_value(7.6), run_time=2.2, rate_func=rate_functions.ease_in_out_sine)
        self.caption("Enough energy and the right orientation: it reacts.", wait=0.6)
        ea = DoubleArrow(P(2.2, 0), P(2.2, 80), buff=0, color=C3, stroke_width=4, tip_length=0.2)
        top = DashedLine(P(1.8, 80), P(4, 80), color=GREY_A, stroke_width=2)
        base = DashedLine(P(0, 0), P(8, 0), color=GREY_A, stroke_width=2)
        dh = DoubleArrow(P(6.6, 0), P(6.6, -50), buff=0, color=HI, stroke_width=4, tip_length=0.2)
        ts = T("transition state", 24, GREY_A).next_to(P(4, 80), UP, buff=0.12)
        self.play(Create(top), Create(base), GrowFromCenter(ea), FadeIn(ts))
        panel = side_panel(T("Ea = 80 kJ/mol", MID, C3), T("ΔH = −50 kJ/mol", MID, HI), T("(exothermic)", 26, HI),
                           center_x=5.2, width=3.0, top=1.6, buff=0.25)
        self.play(Write(panel[0]))
        self.play(GrowFromCenter(dh), Write(panel[1:]))
        self.caption("ΔH = products − reactants = −50 kJ/mol.", wait=1.0)
        self.caption("Hotter: more collisions reach Ea, so it's faster.", wait=1.5)
        self.ending("Where are Ea and ΔH on your energy diagram?")
