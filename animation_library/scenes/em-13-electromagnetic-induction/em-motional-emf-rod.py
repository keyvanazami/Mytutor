import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-motional-emf-rod",
    "title": "Motional emf: a rod sliding on rails in a magnetic field",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 13: Electromagnetic Induction",
    "ced_topics": ["13.2", "13.3"],
    "concept": "A conducting rod moving through a magnetic field has emf ε = BLv because the magnetic force qv × B pushes charges along it; the induced current I = ε/R feels a force BIL that opposes the motion (Lenz's law)",
    "description": "A rod slides right at 3 m/s on rails through B = 0.4 T into the page, with a 2 Ω resistor across the left end. Plus charges in the rod are pushed up by qv × B, giving ε = BLv = 0.6 V; current 0.3 A flows counterclockwise around the circuit as the enclosed area grows, and the force on the rod, F = BIL = 0.06 N, points left against its velocity.",
    "tags": ["motional emf", "emf = BLv", "sliding rod on rails", "Lenz's law", "induced current direction", "magnetic force on moving charges", "retarding force on rod", "F = BIL", "increasing area flux"],
    "aliases": ["how do I find the emf of a moving rod", "which way does current flow in a sliding rod", "why does the rod slow down"],
    "example": "B = 0.4 T, L = 0.5 m, v = 3 m/s, R = 2 Ω: ε = 0.6 V, I = 0.3 A, F = 0.06 N",
}


class EmMotionalEmfRod(BoardScene):
    def construct(self):
        self.title("Motional emf of a sliding rod")
        xl, xr, yb, yt = -6.0, 0.6, -1.6, 1.6
        xs = VGroup()
        for x in np.arange(-5.2, 0.4, 0.8):
            for y in (-1.0, 0.0, 1.0):
                d = 0.1
                xs.add(VGroup(Line([x - d, y - d, 0], [x + d, y + d, 0]), Line([x - d, y + d, 0], [x + d, y - d, 0])).set_color(C1).set_stroke(width=3, opacity=0.7))
        rails = VGroup(Line([xl, yt, 0], [xr, yt, 0], color=GREY_A, stroke_width=5), Line([xl, yb, 0], [xr, yb, 0], color=GREY_A, stroke_width=5))
        res = VGroup(Line([xl, yt, 0], [xl, 0.6, 0], color=GREY_A, stroke_width=4), spring([xl, 0.6, 0], [xl, -0.6, 0], coils=4, width=0.2, color=CHALK),
                     Line([xl, -0.6, 0], [xl, yb, 0], color=GREY_A, stroke_width=4))
        rl = T("2 Ω", SMALL).next_to(res, RIGHT, buff=0.25)
        bl = T("B = 0.4 T (into page)", SMALL, C1).move_to([-2.7, 2.35, 0])
        self.play(FadeIn(xs), Create(rails), Create(res), Write(rl), Write(bl), run_time=1.2)
        xt = ValueTracker(-3.4)
        rod = always_redraw(lambda: Line([xt.get_value(), yb - 0.15, 0], [xt.get_value(), yt + 0.15, 0], color=C3, stroke_width=10))
        vA = always_redraw(lambda: Arrow([xt.get_value() + 0.1, 0.0, 0], [xt.get_value() + 1.2, 0.0, 0], buff=0, color=C2, stroke_width=6))
        vl = always_redraw(lambda: T("v = 3 m/s", 24, C2).next_to([xt.get_value() + 1.0, 0.0, 0], UP, buff=0.2))
        Ll = T("rod length L = 0.5 m", 24, C3).move_to([-0.6, -2.25, 0])
        self.play(FadeIn(rod), GrowArrow(vA), FadeIn(vl), FadeIn(Ll))
        self.caption("A rod slides right through B into the page.", wait=0.2)
        self.play(xt.animate.set_value(-2.6), run_time=1.0, rate_func=linear)
        pq = always_redraw(lambda: VGroup(*[T("+", SMALL, C3).move_to([xt.get_value() + 0.35, y, 0]) for y in (1.0, 1.3)],
                                          *[T("−", SMALL, C1).move_to([xt.get_value() + 0.35, y, 0]) for y in (-1.0, -1.3)]))
        self.play(FadeIn(pq), xt.animate.set_value(-2.2), run_time=0.8, rate_func=linear)
        self.caption("qv × B pushes + charges up the rod.", color=C3, wait=0.6)
        panel = side_panel(T("ε = B L v", MID, HI), T("= (0.4)(0.5)(3) = 0.6 V", SMALL), T("I = ε / R = 0.3 A", SMALL, C2),
                           T("F = B I L = 0.06 N, left", SMALL, C4), center_x=4.3, width=4.6, top=2.4)
        self.play(Write(panel[0]), Write(panel[1]), xt.animate.set_value(-1.8), run_time=1.0, rate_func=linear)
        self.caption("ε = BLv = (0.4 T)(0.5 m)(3 m/s) = 0.6 V.", color=HI, wait=0.4)
        # current loop arrows (counterclockwise: up the rod, left on top, down resistor, right on bottom)
        cur = always_redraw(lambda: VGroup(
            Arrow([xt.get_value() - 0.6, yt + 0.25, 0], [xt.get_value() - 1.6, yt + 0.25, 0], buff=0, color=HI, stroke_width=5, max_tip_length_to_length_ratio=0.3),
            Arrow([xl + 1.0, yb - 0.25, 0], [xl + 2.0, yb - 0.25, 0], buff=0, color=HI, stroke_width=5, max_tip_length_to_length_ratio=0.3)))
        self.play(FadeIn(cur), Write(panel[2]), xt.animate.set_value(-1.4), run_time=1.0, rate_func=linear)
        self.caption("Current 0.3 A flows counterclockwise.", color=HI, wait=0.4)
        fA = always_redraw(lambda: Arrow([xt.get_value() - 0.1, -0.6, 0], [xt.get_value() - 1.1, -0.6, 0], buff=0, color=C4, stroke_width=7))
        self.play(GrowArrow(fA), Write(panel[3]), xt.animate.set_value(-1.0), run_time=1.0, rate_func=linear)
        self.caption("Force BIL on the rod points left, against v.", color=C4, wait=0.4)
        self.play(xt.animate.set_value(-0.6), run_time=1.0, rate_func=linear)
        self.caption("Lenz: growing flux in → current makes B out.", wait=1.4)
        self.ending("Which way is the flux through your circuit changing?")
