import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-water-potential",
    "title": "Osmosis and water potential",
    "courses": ["AP Biology"],
    "unit": "Bio 2: Cells",
    "ced_topics": ["2.7"],
    "concept": "Water moves by osmosis from higher to lower water potential, Ψ = Ψs + Ψp; dissolved solute lowers Ψs = −iCRT, and in plant cells the wall's pressure potential rises as water enters, so a cell gains water in a hypotonic solution and loses it (plasmolysis) in a hypertonic one",
    "description": "A plant cell with Ψ = −0.6 MPa sits in two beakers. In pure water (Ψ = 0) arrows of water point inward, the membrane swells against the wall and the cell becomes turgid as Ψp rises. In 0.3 M sucrose, Ψs = −(1)(0.3)(0.0831)(295) ≈ −7.4 bar ≈ −0.74 MPa, lower than the cell, so arrows point outward and the membrane pulls away from the wall (plasmolysis).",
    "tags": ["water potential", "osmosis", "solute potential", "pressure potential", "psi equals psi s plus psi p", "minus iCRT", "hypotonic hypertonic isotonic", "turgor pressure", "plasmolysis", "tonicity"],
    "aliases": ["which way will water move", "how to calculate solute potential", "what happens to a plant cell in salt water"],
    "example": "cell Ψ = −0.6 MPa; pure water Ψ = 0; 0.3 M sucrose at 22 °C: Ψs ≈ −0.74 MPa",
}


def beaker(cx, color=C1):
    w, top, bot = 4.6, 0.75, -2.4
    walls = VMobject(color=GREY_A, stroke_width=4).set_points_as_corners(
        [[cx - w / 2, top + 0.2, 0], [cx - w / 2, bot, 0], [cx + w / 2, bot, 0], [cx + w / 2, top + 0.2, 0]])
    water = Rectangle(width=w - 0.08, height=top - bot - 0.05, stroke_width=0).set_fill(color, 0.18)
    water.move_to([cx, (top + bot) / 2 - 0.02, 0])
    return VGroup(water, walls)


def cell(cx, cy=-0.75, scale=1.0):
    wall = RoundedRectangle(width=2.2, height=1.5, corner_radius=0.3, color=C2, stroke_width=6).move_to([cx, cy, 0])
    mem = RoundedRectangle(width=1.8 * scale, height=1.15 * scale, corner_radius=0.25, color=HI, stroke_width=3)
    mem.set_fill(C2, 0.35).move_to([cx, cy, 0])
    return wall, mem


class BioWaterPotential(BoardScene):
    def construct(self):
        self.title("Water potential and osmosis")
        rule = T("Ψ = Ψs + Ψp      water moves high Ψ → low Ψ", SMALL, HI).move_to([0, 2.45, 0])
        self.play(Write(rule))
        self.caption("Water moves from higher Ψ to lower Ψ.", wait=0.8)

        bl, br = beaker(-3.4), beaker(3.4, C3)
        wl, ml = cell(-3.4)
        wr, mr = cell(3.4)
        lab_l = T("pure water: Ψ = 0", SMALL, C1).move_to([-3.4, 1.45, 0])
        lab_r = T("0.3 M sucrose", SMALL, C3).move_to([3.4, 1.45, 0])
        cl = T("cell Ψ = −0.6 MPa", 24).move_to([-3.4, -1.95, 0])
        cr = T("cell Ψ = −0.6 MPa", 24).move_to([3.4, -1.95, 0])
        self.play(FadeIn(bl), FadeIn(br), Write(lab_l), Write(lab_r), run_time=1.0)
        self.play(Create(wl), FadeIn(ml), Create(wr), FadeIn(mr), Write(cl), Write(cr), run_time=1.0)
        self.caption("Pure water (Ψ = 0) is higher than the cell.", wait=0.8)

        def arrows(cx, inward, color):
            g = VGroup()
            for d in (LEFT, RIGHT, UP):
                far = np.array([cx, -0.75, 0]) + d * (1.85 if d is not UP else 1.25)
                near = np.array([cx, -0.75, 0]) + d * (1.2 if d is not UP else 0.8)
                g.add(Arrow(far if inward else near, near if inward else far, buff=0, color=color, stroke_width=6,
                            max_tip_length_to_length_ratio=0.4))
            return g
        a_in = arrows(-3.4, True, C1)
        self.play(LaggedStart(*[GrowArrow(a) for a in a_in], lag_ratio=0.2), run_time=0.9)
        big = RoundedRectangle(width=2.1, height=1.4, corner_radius=0.28, color=HI, stroke_width=3).set_fill(C2, 0.5)
        big.move_to(ml)
        tl = T("turgid", SMALL, C2).move_to([-4.85, 0.35, 0])
        self.play(Transform(ml, big), Write(tl), run_time=1.2)
        self.caption("Water flows in; the wall pushes back, so Ψp rises.", wait=1.2)

        lab_r2 = T("0.3 M sucrose: Ψ ≈ −0.74 MPa", SMALL, C3).move_to([3.4, 1.45, 0])
        fit_width(lab_r2, 6.3)
        lab_r2.move_to([3.4, 1.45, 0])
        self.play(ReplacementTransform(lab_r, lab_r2))
        self.caption("Ψs = −iCRT = −(1)(0.3)(0.0831)(295) ≈ −7.4 bar", wait=1.2)
        self.caption("That is −0.74 MPa: lower than the cell's −0.6.", wait=1.0)
        a_out = arrows(3.4, False, C3)
        self.play(LaggedStart(*[GrowArrow(a) for a in a_out], lag_ratio=0.2), run_time=0.9)
        small = RoundedRectangle(width=1.2, height=0.75, corner_radius=0.2, color=HI, stroke_width=3).set_fill(C2, 0.35)
        small.move_to(mr)
        pl = T("plasmolysis", SMALL, C3).move_to([5.0, 0.35, 0])
        self.play(Transform(mr, small), Write(pl), run_time=1.2)
        self.caption("Water leaves; the membrane pulls off the wall.", wait=1.5)
        self.ending("Which side has the lower Ψ in your problem?")
