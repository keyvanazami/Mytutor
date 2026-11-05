import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-conductor-equilibrium",
    "title": "Conductors in electrostatic equilibrium: charge on the surface, E = 0 inside",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 10: Conductors and Capacitors",
    "ced_topics": ["10.1"],
    "concept": "In electrostatic equilibrium, excess charge on a conductor sits on its outer surface, the field inside the conductor is zero, the field just outside is perpendicular to the surface, and the whole conductor is one equipotential",
    "description": "Extra positive charges are dropped inside a solid conducting sphere; they repel, move outward and spread evenly over the surface. A test point inside shows E = 0, field arrows appear just outside pointing straight out (perpendicular to the surface), and a Gaussian surface drawn just inside the metal encloses no charge.",
    "tags": ["conductor in electrostatic equilibrium", "charge on surface of conductor", "electric field inside conductor is zero", "field perpendicular to surface", "equipotential conductor", "excess charge", "Gaussian surface inside conductor", "free electrons", "charged metal sphere"],
    "aliases": ["why does charge go to the surface of a conductor", "why is the field zero inside a conductor", "where does excess charge go on a metal"],
    "example": "a solid metal sphere given 12 extra positive charges",
}


class EmConductorEquilibrium(BoardScene):
    def construct(self):
        self.title("Charge on a conductor")
        C = np.array([-2.8, -0.05, 0])
        R = 1.9
        metal = Circle(radius=R, color=GREY_A, stroke_width=5).set_fill(GREY_D, 0.55).move_to(C)
        mlab = T("metal sphere", SMALL, GREY_A).move_to(C + UP * (R + 0.4) + LEFT * 2.3)
        self.play(FadeIn(metal), Write(mlab))
        rng = np.random.default_rng(3)
        n = 12
        starts = [C + np.array([*(rng.uniform(-0.9, 0.9, 2)), 0]) for _ in range(n)]
        charges = VGroup(*[VGroup(Circle(radius=0.17, color=C3, fill_opacity=0.9, stroke_width=2), T("+", 22, BOARD)).move_to(p)
                           for p in starts])
        self.play(LaggedStart(*[FadeIn(c, scale=0.5) for c in charges], lag_ratio=0.08), run_time=1.0)
        self.caption("Put extra charge inside a conductor.", wait=0.8)
        # repulsion jitter, then out to the surface
        self.play(*[c.animate.shift((lambda v: v / np.linalg.norm(v))(c.get_center() - C + np.array([1e-3, 1e-3, 0])) * 0.4) for c in charges], run_time=0.8)
        self.caption("Free charges repel and push each other apart.", wait=0.4)
        ends = [C + (R - 0.2) * np.array([np.cos(a), np.sin(a), 0]) for a in np.linspace(0, TAU, n, endpoint=False) + 0.2]
        order = np.argsort([np.arctan2(*(p - C)[[1, 0]]) for p in starts])
        self.play(*[charges[int(i)].animate.move_to(ends[k]) for k, i in enumerate(order)], run_time=1.8)
        self.caption("In equilibrium they sit on the outer surface.", color=C3, wait=1.0)
        test = Dot(C + LEFT * 0.5 + UP * 0.3, color=HI, radius=0.1)
        e0 = T("E = 0", MID, HI).next_to(test, RIGHT, buff=0.2)
        gs = DashedVMobject(Circle(radius=R - 0.55, color=C2, stroke_width=3).move_to(C), num_dashes=36)
        self.play(FadeIn(test), Write(e0), Create(gs))
        self.caption("Inside: E = 0, so nothing moves any more.", color=HI, wait=1.0)
        outs = VGroup()
        for k in range(n):
            u = (ends[k] - C) / np.linalg.norm(ends[k] - C)
            p = C + u * (R + 0.08)
            outs.add(Arrow(p, p + u * 0.8, buff=0, color=C1, stroke_width=5, max_tip_length_to_length_ratio=0.3))
        self.play(LaggedStart(*[GrowArrow(a) for a in outs], lag_ratio=0.06), run_time=1.2)
        panel = side_panel(T("Excess charge: on the surface", SMALL, C3), T("E = 0 inside the metal", SMALL, HI),
                           T("E ⊥ surface just outside", SMALL, C1), T("Gauss: Qenc = 0 inside", SMALL, C2),
                           T("whole conductor: one V", SMALL), center_x=3.7, width=5.4, top=2.3)
        self.play(Write(panel), run_time=2.0)
        self.caption("Outside, E points straight out from the surface.", color=C1, wait=1.6)
        self.ending("Where can charge sit on the conductor in your problem?")
