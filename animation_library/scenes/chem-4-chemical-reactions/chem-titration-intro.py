import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-titration-intro",
    "title": "Titration: finding an unknown concentration",
    "courses": ["AP Chemistry"],
    "unit": "Chem 4: Chemical Reactions",
    "ced_topics": ["4.6"],
    "concept": "In a titration a solution of known concentration is added until the equivalence point, where moles of titrant match moles of analyte by the balanced equation; the indicator's color change marks the endpoint",
    "description": "A burette drips 0.100 M NaOH into 25.0 mL of HCl with phenolphthalein; the burette level falls and the volume counter climbs until the flask turns pink at 20.0 mL; a panel works out mol NaOH = 0.100 M × 0.0200 L = 0.00200 mol = mol HCl (1 : 1), and [HCl] = 0.00200 mol ÷ 0.0250 L = 0.0800 M.",
    "tags": ["titration", "equivalence point", "endpoint", "indicator", "phenolphthalein", "burette", "unknown concentration", "molarity", "moles of acid equal moles of base", "standard solution"],
    "aliases": ["how do I find the concentration from a titration", "what is the equivalence point", "how much base is needed to neutralize the acid"],
    "example": "25.0 mL HCl titrated with 0.100 M NaOH, equivalence at 20.0 mL → 0.0800 M HCl",
}


class ChemTitrationIntro(BoardScene):
    def construct(self):
        self.title("Titration")
        bx, top, bot = -3.6, 2.75, 0.35
        tube = Rectangle(width=0.5, height=top - bot, color=GREY_A, stroke_width=3).move_to([bx, (top + bot) / 2, 0])
        tip = Polygon([bx - 0.25, bot, 0], [bx + 0.25, bot, 0], [bx + 0.06, bot - 0.45, 0], [bx - 0.06, bot - 0.45, 0],
                      color=GREY_A, stroke_width=3)
        ticks = VGroup(*[Line([bx - 0.25, top - 0.25 - k * 0.4, 0], [bx - 0.05, top - 0.25 - k * 0.4, 0], color=GREY_A,
                              stroke_width=2) for k in range(6)])
        V = ValueTracker(0.0)
        full = top - bot - 0.3
        liquid = always_redraw(lambda: Rectangle(width=0.44, height=max(0.01, full * (1 - V.get_value() / 32)),
                                                 stroke_width=0, fill_color=BLUE_C, fill_opacity=0.6)
                               .align_to([0, bot + 0.02, 0], DOWN).set_x(bx))
        bl = T("0.100 M NaOH", 26, BLUE_B).next_to(tube, LEFT, buff=0.25).shift(UP * 0.6)
        fy = -1.75
        flask = Polygon([bx - 0.3, fy + 0.85, 0], [bx + 0.3, fy + 0.85, 0], [bx + 0.3, fy + 0.3, 0], [bx + 1.2, fy - 0.85, 0],
                        [bx - 1.2, fy - 0.85, 0], [bx - 0.3, fy + 0.3, 0], color=GREY_A, stroke_width=3)
        sol_pts = [[bx - 0.75, fy - 0.27, 0], [bx + 0.75, fy - 0.27, 0], [bx + 1.17, fy - 0.82, 0], [bx - 1.17, fy - 0.82, 0]]
        pink = ValueTracker(0.0)
        sol = always_redraw(lambda: Polygon(*sol_pts, stroke_width=0).set_fill(
            interpolate_color(ManimColor(GREY_D), ManimColor(PINK), pink.get_value()), 0.35 + 0.4 * pink.get_value()))
        fl = T("25.0 mL HCl", 26, CHALK).next_to(flask, RIGHT, buff=0.25)
        drop = always_redraw(lambda: Dot([bx, bot - 0.55 - 0.9 * ((V.get_value() * 1.5) % 1), 0], radius=0.07, color=BLUE_B)
                             .set_opacity(1 if 0 < V.get_value() < 20 else 0))
        vr = always_redraw(lambda: T(f"V = {V.get_value():.1f} mL", MID, HI).move_to([-1.3, 1.6, 0]))
        self.play(Create(tube), Create(tip), FadeIn(ticks), FadeIn(liquid), FadeIn(bl), run_time=0.8)
        self.play(Create(flask), FadeIn(sol), FadeIn(fl), FadeIn(vr), run_time=0.8)
        self.add(drop)
        self.caption("Add 0.100 M NaOH to 25.0 mL of HCl.", wait=0.2)
        self.play(V.animate.set_value(19.0), run_time=3.0, rate_func=linear)
        self.play(V.animate.set_value(20.0), pink.animate.set_value(1.0), run_time=1.0, rate_func=linear)
        self.caption("Indicator turns pink: equivalence at 20.0 mL.", wait=0.8)
        panel = side_panel(T("HCl + NaOH → NaCl + H₂O", 30, CHALK),
                           T("mol NaOH = 0.100 × 0.0200 L", 30, BLUE_B),
                           T("= 0.00200 mol = mol HCl", 30, BLUE_B),
                           T("[HCl] = 0.00200 ÷ 0.0250 L", 30, CHALK),
                           T("= 0.0800 M", BIG, HI), center_x=3.6, width=5.6, top=2.6, buff=0.32)
        self.play(Write(panel[0]), run_time=0.8)
        self.play(Write(panel[1]), Write(panel[2]), run_time=1.4)
        self.caption("At equivalence: mol base = mol acid (1 : 1).", wait=0.8)
        self.play(Write(panel[3]), Write(panel[4]), run_time=1.4)
        self.caption("Divide by the acid's volume to get its molarity.", wait=1.5)
        self.ending("What is the mole ratio in your titration reaction?")
