import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-field-charged-rod",
    "title": "Electric field of a charged rod by adding up pieces dq",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 8: Electric Charges, Fields, and Gauss's Law",
    "ced_topics": ["8.3", "8.4"],
    "concept": "The field of a continuous charge distribution is the vector sum (integral) of the fields k dq / r² of its small pieces, and symmetry often cancels some components",
    "description": "A uniformly charged positive rod is chopped into pieces dq; for a point P above its middle, each piece's dE points away from it, mirror-image pieces have sideways components that cancel and vertical components that add, more pairs are added, and the total field points straight up, written as E = ∫ k λ h dx / r³.",
    "tags": ["electric field of a rod", "continuous charge distribution", "dq integration", "line of charge", "linear charge density lambda", "symmetry cancels components", "superposition of electric fields", "dE = k dq / r^2", "field on perpendicular bisector"],
    "aliases": ["how do I find the electric field of a charged rod", "why do the x components cancel", "how to set up the integral for E"],
    "example": "uniform +λ rod, point P a distance h above its middle",
}


class EmFieldChargedRod(BoardScene):
    def construct(self):
        self.title("Field of a charged rod")
        cx, ry, h = -3.0, -2.0, 2.4
        P = np.array([cx, ry + h, 0])
        rod = Line([cx - 3, ry, 0], [cx + 3, ry, 0], color=C3, stroke_width=16)
        plus = VGroup(*[T("+", SMALL, BOARD).move_to([cx + x, ry, 0]) for x in np.arange(-2.5, 2.6, 0.5)])
        pdot = Dot(P, color=HI, radius=0.09)
        plab = T("P", SMALL, HI).next_to(pdot, DL, buff=0.12)
        self.play(Create(rod), FadeIn(plus), FadeIn(pdot), Write(plab), run_time=1.2)

        def piece(d):
            return Rectangle(width=0.32, height=0.34, stroke_color=HI, stroke_width=4).move_to([cx + d, ry, 0])

        def dE(d, s=11.0, color=C1):
            v = P - np.array([cx + d, ry, 0])
            r2 = v @ v
            return Arrow(P, P + v / np.sqrt(r2) * s / r2, buff=0, color=color, stroke_width=6,
                         max_tip_length_to_length_ratio=0.22)

        pl, pr = piece(-2.0), piece(2.0)
        rl = DashedLine([cx - 2.0, ry, 0], P, color=GREY_A, stroke_width=2)
        dql = T("dq", SMALL, HI).next_to(pl, DOWN, buff=0.12)
        rlab = T("r", SMALL, GREY_A).move_to(rl.get_center() + LEFT * 0.3)
        self.play(Create(pl), Write(dql), Create(rl), Write(rlab))
        self.caption("Chop the rod into tiny pieces dq.", wait=0.8)
        aL = dE(-2.0)
        self.play(GrowArrow(aL))
        self.caption("Each piece adds dE = k dq / r², pointing away.", wait=1.2)

        aR = dE(2.0)
        rr = DashedLine([cx + 2.0, ry, 0], P, color=GREY_A, stroke_width=2)
        self.play(Create(pr), Create(rr), GrowArrow(aR))
        # components
        vL, vR = aL.get_end() - P, aR.get_end() - P
        hx = VGroup(Arrow(P, P + RIGHT * vL[0], buff=0, color=C4, stroke_width=6, max_tip_length_to_length_ratio=0.35),
                    Arrow(P, P + RIGHT * vR[0], buff=0, color=C4, stroke_width=6, max_tip_length_to_length_ratio=0.35))
        vy = Arrow(P, P + UP * (vL[1] + vR[1]), buff=0, color=C2, stroke_width=7, max_tip_length_to_length_ratio=0.2)
        self.play(GrowArrow(hx[0]), GrowArrow(hx[1]))
        cancel = T("cancel", SMALL, C4).move_to(P + DOWN * 0.9)
        self.play(Write(cancel), hx.animate.set_opacity(0.15))
        self.caption("Mirror pieces: the sideways parts cancel.", color=C4, wait=1.0)
        self.play(GrowArrow(vy), FadeOut(VGroup(aL, aR, rl, rr, rlab)))
        self.caption("The parts perpendicular to the rod add.", color=C2, wait=1.0)

        more = VGroup(*[dE(d) for d in (-1.0, 1.0, -0.4, 0.4, 0.0)])
        pieces = VGroup(*[piece(d) for d in (-1.0, 1.0, -0.4, 0.4)])
        self.play(FadeOut(hx), FadeOut(cancel), Create(pieces), LaggedStart(*[GrowArrow(a) for a in more], lag_ratio=0.15), run_time=1.4)
        total = Arrow(P, P + UP * 2.2, buff=0, color=HI, stroke_width=9, max_tip_length_to_length_ratio=0.15)
        elab = T("E", MID, HI).next_to(total.get_end(), RIGHT, buff=0.15)
        self.play(ReplacementTransform(VGroup(more, vy), total), Write(elab))
        panel = side_panel(T("dE = k dq / r²", SMALL), T("dq = λ dx", SMALL), T("keep only dE cos θ,  cos θ = h / r", SMALL, C2),
                           T("E = ∫ k λ h dx / r³", SMALL, HI), T("r² = x² + h²", SMALL), center_x=3.6, width=5.6, top=2.4)
        self.play(Write(panel), run_time=1.6)
        self.caption("Integrate over the rod: E points straight up.", wait=1.6)
        self.ending("Which components cancel by symmetry in your problem?")
