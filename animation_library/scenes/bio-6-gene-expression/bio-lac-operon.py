import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-lac-operon",
    "title": "The lac operon: an inducible operon",
    "courses": ["AP Biology"],
    "unit": "Bio 6: Gene Expression and Regulation",
    "ced_topics": ["6.5"],
    "concept": "In bacteria, genes for one job can share a promoter and operator (an operon); in the inducible lac operon a repressor made by lacI binds the operator and blocks RNA polymerase, and when lactose is present allolactose binds the repressor, changes its shape and releases it so the lactose-digesting genes are transcribed",
    "description": "A strip of DNA: lacI, promoter, operator, lacZ, lacY, lacA. The lacI gene makes a repressor that settles on the operator; RNA polymerase lands on the promoter, bumps into the repressor and stops. Then allolactose molecules arrive, one binds the repressor, which tilts and floats off; RNA polymerase slides across lacZ, lacY and lacA as one mRNA grows beneath them.",
    "tags": ["lac operon", "operon", "repressor protein", "operator", "promoter", "inducible operon", "allolactose inducer", "negative regulation", "gene regulation in bacteria", "RNA polymerase blocked"],
    "aliases": ["how does the lac operon work", "what does the repressor do in the lac operon", "difference between inducible and repressible operons"],
    "example": "E. coli lac operon: no lactose → off; lactose present → on",
}


class BioLacOperon(BoardScene):
    def construct(self):
        self.title("The lac operon")
        y = -0.6
        dna = Line([-6.4, y, 0], [6.4, y, 0], color=GREY_B, stroke_width=6)
        parts = [("lacI", -6.1, -4.6, C4), ("promoter", -3.9, -2.3, GREY_B), ("operator", -2.3, -0.9, C3),
                 ("lacZ", -0.9, 1.0, C2), ("lacY", 1.0, 2.8, C2), ("lacA", 2.8, 4.6, C2)]
        segs = VGroup()
        for name, a, b, col in parts:
            r = Rectangle(width=b - a, height=0.6, color=col, stroke_width=3).set_fill(col, 0.35).move_to([(a + b) / 2, y, 0])
            lab = T(name, 24 if len(name) > 5 else SMALL).move_to(r)
            segs.add(VGroup(r, lab))
        self.play(Create(dna), LaggedStart(*[FadeIn(s) for s in segs], lag_ratio=0.12), run_time=1.4)
        br = Brace(VGroup(segs[3], segs[5]), DOWN, color=C2)
        bl = T("genes to use lactose", SMALL, C2).next_to(br, DOWN, buff=0.1)
        self.play(FadeIn(br), Write(bl))
        self.caption("One promoter controls all three lactose genes.", wait=0.8)

        rep = RoundedRectangle(width=1.65, height=0.8, corner_radius=0.25, color=C4, stroke_width=3).set_fill(C4, 0.6)
        rl = T("repressor", 22).move_to(rep)
        repg = VGroup(rep, rl).move_to([-5.35, 1.2, 0])
        self.play(FadeIn(repg, shift=UP * 0.5))
        self.play(repg.animate.move_to([-1.6, y + 0.72, 0]), run_time=1.0)
        self.caption("No lactose: the repressor sits on the operator.", wait=0.6)
        pol = Ellipse(width=1.6, height=0.95, color=C1, stroke_width=3).set_fill(C1, 0.45)
        pl = T("RNA pol", 22).move_to(pol)
        polg = VGroup(pol, pl).move_to([-3.1, 2.2, 0])
        self.play(FadeIn(polg))
        self.play(polg.animate.move_to([-3.1, y + 0.8, 0]), run_time=0.7)
        self.play(polg.animate.shift(RIGHT * 0.25), run_time=0.3)
        self.play(polg.animate.shift(LEFT * 0.25), Indicate(repg, color=RED), run_time=0.4)
        self.caption("RNA polymerase is blocked, so the genes stay off.", wait=0.8)

        lac = VGroup(*[RegularPolygon(6, color=HI).set_fill(HI, 0.7).scale(0.17).move_to(p)
                       for p in ([0.5, 2.4, 0], [1.7, 1.9, 0], [3.0, 2.5, 0], [4.3, 1.8, 0])])
        ll = T("allolactose", SMALL, HI).move_to([5.3, 2.5, 0])
        self.play(FadeIn(lac), Write(ll))
        self.play(lac[0].animate.move_to(repg.get_top() + DOWN * 0.05), run_time=0.8)
        self.caption("Lactose present: allolactose binds the repressor.", wait=0.4)
        self.play(VGroup(repg, lac[0]).animate.rotate(0.5).shift(UP * 2.0 + LEFT * 0.4), run_time=1.0)
        mrna = VMobject(color=C3, stroke_width=4)
        pts = [[x, y - 1.25 + 0.1 * np.sin(6 * x), 0] for x in np.linspace(-0.9, 4.6, 80)]
        mrna.set_points_smoothly(pts)
        self.play(FadeOut(br), FadeOut(bl))
        self.play(polg.animate.move_to([4.0, y + 0.8, 0]), Create(mrna), run_time=2.2, rate_func=linear)
        mlab = T("mRNA → lactose enzymes", SMALL, C3).move_to([-3.6, y - 1.3, 0])
        self.play(Write(mlab))
        self.caption("The repressor lets go: the genes are transcribed.", wait=1.4)
        self.ending("Is the repressor bound or released in your problem?")
