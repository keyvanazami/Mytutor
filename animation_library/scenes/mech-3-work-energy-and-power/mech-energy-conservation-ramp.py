import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-energy-conservation-ramp",
    "title": "Conservation of energy on a track: K and U trade places",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 3: Work, Energy, and Power",
    "ced_topics": ["3.3", "3.4"],
    "concept": "With no friction, the mechanical energy K + U of an object-Earth system stays constant: gravitational potential energy mgh turns into kinetic energy ½mv² and back",
    "description": "A 2 kg cart starts at rest 5 m up a frictionless track. As it rolls down and up a 2.5 m hill, live energy bars show U = mgh shrinking from 100 J to 0 while K grows to 100 J (v = 10 m/s at the bottom), then sharing 50 J and 50 J on the hill; the total bar stays at 100 J the whole time.",
    "tags": ["conservation of energy", "kinetic energy", "gravitational potential energy", "mgh", "energy bar chart", "roller coaster", "frictionless track", "mechanical energy", "speed at the bottom", "K + U constant"],
    "aliases": ["how fast is it at the bottom of the hill", "how do I use energy bar charts", "why does height not depend on the path"],
    "example": "2 kg cart from 5 m, g = 10 m/s²: E = 100 J, v = 10 m/s at the bottom, K = U = 50 J at 2.5 m",
}


def h_of(s):
    return 5 * np.cos(np.pi * s) ** 2 if s <= 0.5 else 2.5 * np.sin(np.pi * (s - 0.5)) ** 2


class MechEnergyConservationRamp(BoardScene):
    def construct(self):
        self.title("Energy on a frictionless track")
        X0, X1, Y0, k = -6.2, 0.4, -2.2, 0.85

        def P(s):
            return np.array([X0 + (X1 - X0) * s, Y0 + k * h_of(s), 0])

        track = VMobject(color=GREY_A, stroke_width=4).set_points_smoothly([P(s) for s in np.linspace(0, 1, 60)])
        base = Line([X0 - 0.2, Y0, 0], [X1 + 0.2, Y0, 0], color=GREY_D, stroke_width=2)
        h5 = T("5 m", SMALL, GREY_A).next_to(P(0), LEFT, buff=0.15)
        self.play(Create(base), Create(track), FadeIn(h5), run_time=1.0)
        st = ValueTracker(0.0)
        cart = always_redraw(lambda: Dot(P(st.get_value()) + UP * 0.2, color=C3, radius=0.2))
        # bars
        bx = {"U": 2.6, "K": 4.0, "E": 5.4}
        cols = {"U": C1, "K": C2, "E": HI}
        sc = 3.4 / 100

        def vals():
            U = 100 * h_of(st.get_value()) / 5
            return {"U": U, "K": 100 - U, "E": 100}

        def bars():
            g = VGroup()
            for key, val in vals().items():
                hgt = max(val * sc, 0.001)
                r = Rectangle(width=0.9, height=hgt, stroke_width=0, fill_color=cols[key], fill_opacity=0.75)
                r.move_to([bx[key], Y0 + hgt / 2, 0])
                g.add(r, T(f"{val:.0f} J", 22, cols[key]).next_to([bx[key], Y0 + hgt, 0], UP, buff=0.1))
            return g

        labels = VGroup(*[T(n, SMALL, cols[n]).move_to([bx[n], Y0 - 0.3, 0]) for n in bx])
        axis = Line([1.9, Y0, 0], [6.1, Y0, 0], color=GREY_B, stroke_width=2)
        bar = always_redraw(bars)
        self.play(FadeIn(cart), Create(axis), FadeIn(labels), FadeIn(bar), run_time=0.8)
        self.caption("At the top: all potential, U = mgh = 100 J.", wait=1.2)
        self.play(st.animate.set_value(0.5), run_time=2.4, rate_func=rate_functions.ease_in_sine)
        self.caption("At the bottom: all kinetic, K = 100 J.", wait=0.8)
        panel = side_panel(T("½ (2) v² = 100", SMALL), T("v = 10 m/s", SMALL, C2), center_x=-2.6, width=3.0, top=2.6, buff=0.2)
        self.play(Write(panel))
        self.wait(0.8)
        self.play(st.animate.set_value(1.0), run_time=2.2, rate_func=rate_functions.ease_out_sine)
        self.caption("On the 2.5 m hill: 50 J of each.", wait=1.4)
        self.play(Indicate(bar, scale_factor=1.05), run_time=1.0)
        self.caption("The total K + U never changes without friction.", wait=1.6)
        self.ending("Where is all U and where is all K in your problem?")
