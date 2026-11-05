import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-continuity-bernoulli",
    "title": "Continuity and Bernoulli: faster flow, lower pressure",
    "courses": ["AP Physics 1"],
    "unit": "Mech 8: Fluids",
    "ced_topics": ["8.4"],
    "concept": "For an incompressible fluid the volume flow rate Av is the same everywhere in a pipe, so the fluid speeds up where the pipe narrows; by Bernoulli's equation (energy conservation) the pressure is lower where the speed is higher",
    "description": "Water flows through a level pipe that narrows from 0.02 m² to 0.01 m². Moving parcels squeeze together and double their speed in the narrow part (A₁v₁ = A₂v₂: 2 m/s → 4 m/s). Standpipes on top show the pressure: the water column over the narrow part is lower. Bernoulli gives P₁ − P₂ = ½ρ(v₂² − v₁²) = ½(1000)(16 − 4) = 6000 Pa.",
    "tags": ["continuity equation", "A1 v1 = A2 v2", "Bernoulli's equation", "fluid flow", "volume flow rate", "pipe narrows speed up", "pressure drops when speed increases", "venturi", "conservation of energy in fluids", "ideal fluid"],
    "aliases": ["why does water speed up in a narrow pipe", "why is pressure lower where fluid moves faster", "how do I use Bernoulli's equation"],
    "example": "A₁ = 0.02 m², v₁ = 2 m/s → A₂ = 0.01 m², v₂ = 4 m/s; P₁ − P₂ = 6000 Pa",
}


class MechContinuityBernoulli(BoardScene):
    def construct(self):
        self.title("Narrow pipe: faster, lower pressure")
        cy = -1.0
        H1, H2 = 0.85, 0.425          # half heights (area ratio 2 : 1)
        xa, xb, xc, xd = -6.4, -1.4, 0.0, 6.4

        def half(x):
            if x <= xb:
                return H1
            if x >= xc:
                return H2
            return H1 + (H2 - H1) * (x - xb) / (xc - xb)

        top = VMobject(color=GREY_A, stroke_width=4).set_points_as_corners([[xa, cy + H1, 0], [xb, cy + H1, 0], [xc, cy + H2, 0], [xd, cy + H2, 0]])
        bottom = VMobject(color=GREY_A, stroke_width=4).set_points_as_corners([[xa, cy - H1, 0], [xb, cy - H1, 0], [xc, cy - H2, 0], [xd, cy - H2, 0]])
        fill = Polygon([xa, cy + H1, 0], [xb, cy + H1, 0], [xc, cy + H2, 0], [xd, cy + H2, 0], [xd, cy - H2, 0], [xc, cy - H2, 0],
                       [xb, cy - H1, 0], [xa, cy - H1, 0], stroke_width=0, fill_color=BLUE_D, fill_opacity=0.35)
        self.play(Create(top), Create(bottom), FadeIn(fill), run_time=1.0)
        # standpipes
        p1x, p2x = -4.0, 3.2
        lev1, lev2 = 2.2, 1.3
        tubes = VGroup()
        for px, hh, lev in ((p1x, H1, lev1), (p2x, H2, lev2)):
            tubes.add(Rectangle(width=0.4, height=2.7 - (cy + hh), stroke_color=GREY_A, stroke_width=3).move_to([px, (2.7 + cy + hh) / 2, 0]))
        cols = VGroup(*[Rectangle(width=0.36, height=lev - (cy + hh), stroke_width=0, fill_color=BLUE_D, fill_opacity=0.6)
                        .move_to([px, (lev + cy + hh) / 2, 0]) for px, hh, lev in ((p1x, H1, lev1), (p2x, H2, lev2))])
        # moving parcels
        rng = np.random.default_rng(3)
        dots = VGroup()
        for i in range(70):
            d = Dot(radius=0.06, color=CHALK)
            d.s = rng.uniform(xa, xd)
            d.f = rng.uniform(-0.85, 0.85)
            d.move_to([d.s, cy + d.f * half(d.s), 0])
            dots.add(d)

        def flow(m, dt):
            for d in m:
                v = 1.2 * H1 / half(d.s)
                d.s += v * dt
                if d.s > xd:
                    d.s -= (xd - xa)
                d.move_to([d.s, cy + d.f * half(d.s), 0])

        dots.add_updater(flow)
        self.add(dots)
        l1 = T("A₁ = 0.02 m², v₁ = 2 m/s", 24, C1).move_to([-3.8, cy - 1.35, 0])
        l2 = T("A₂ = 0.01 m², v₂ = 4 m/s", 24, C2).move_to([3.2, cy - 1.35, 0])
        self.caption("Same volume per second must pass every point.", wait=1.0)
        self.play(FadeIn(l1), FadeIn(l2))
        self.caption("Half the area, twice the speed: A₁v₁ = A₂v₂.", wait=2.0)
        self.play(Create(tubes), run_time=0.6)
        self.play(GrowFromEdge(cols[0], DOWN), GrowFromEdge(cols[1], DOWN), run_time=1.2)
        self.caption("The column over the fast part is lower.", wait=1.6)
        eq = VGroup(T("P₁ − P₂ = ½ρ(v₂² − v₁²)", SMALL, HI), T("= ½(1000)(16 − 4) = 6000 Pa", SMALL, HI)).arrange(DOWN, buff=0.12)
        eq.move_to([-0.4, 2.2, 0])
        self.play(Write(eq), run_time=1.4)
        self.caption("Faster fluid, lower pressure (Bernoulli).", wait=1.8)
        self.ending("Where is your fluid fastest, and its pressure lowest?")
