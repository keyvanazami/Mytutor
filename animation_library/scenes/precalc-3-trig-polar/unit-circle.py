import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "unit-circle",
    "title": "Sine and cosine on the unit circle",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 3: Trigonometric and polar functions",
    "ced_topics": ["P 3.2", "P 3.3"],
    "concept": "on the unit circle, the point at angle θ is (cos θ, sin θ): cosine is the horizontal coordinate and sine the vertical; signs by quadrant and special angles",
    "description": "A point travels round the unit circle; dashed legs show cos θ (across) and sin θ (up) changing size and sign through the quadrants, stopping at 30°, 45° and 60° with their exact values.",
    "tags": ["unit circle", "sine", "cosine", "cos theta", "sin theta", "special angles", "quadrants", "reference angle", "coordinates", "trigonometry"],
    "aliases": ["why is cos the x coordinate", "exact values of sin and cos", "signs of trig functions by quadrant"],
    "example": "angles 30°, 45°, 60°, 150°",
}


class UnitCircle(BoardScene):
    def construct(self):
        self.title("Unit circle: (cos θ, sin θ)")
        c = LEFT * 3 + DOWN * 0.3
        R = 2.4
        circ = Circle(radius=R, color=GREY_B).move_to(c)
        axes = VGroup(Line(c + LEFT * 3, c + RIGHT * 3, color=GREY_B, stroke_width=2), Line(c + DOWN * 2.9, c + UP * 2.9, color=GREY_B, stroke_width=2))
        self.play(Create(axes), Create(circ))
        th = ValueTracker(0.3)
        P = lambda: c + R * np.array([np.cos(th.get_value()), np.sin(th.get_value()), 0])
        rad = always_redraw(lambda: Line(c, P(), color=CHALK, stroke_width=3))
        cosl = always_redraw(lambda: Line(c, [P()[0], c[1], 0], color=C2, stroke_width=6))
        sinl = always_redraw(lambda: Line([P()[0], c[1], 0], P(), color=C3, stroke_width=6))
        dot = always_redraw(lambda: Dot(P(), color=HI))
        arc = always_redraw(lambda: Arc(radius=0.5, start_angle=0, angle=th.get_value(), arc_center=c, color=HI))
        read = always_redraw(lambda: side_panel(
            T(f"θ = {np.degrees(th.get_value()):.0f}°", MID, HI),
            T(f"cos θ = {np.cos(th.get_value()):+.3f}", MID, C2),
            T(f"sin θ = {np.sin(th.get_value()):+.3f}", MID, C3), center_x=3.6))
        self.add(arc, rad, cosl, sinl, dot, read)
        self.caption("Across is cos θ, up is sin θ (radius 1).", wait=1)
        for deg, note in ((30, "30°: (√3/2, 1/2)"), (45, "45°: (√2/2, √2/2)"), (60, "60°: (1/2, √3/2)")):
            self.play(th.animate.set_value(np.radians(deg)), run_time=1)
            self.caption(note, wait=1)
        self.play(th.animate.set_value(np.radians(150)), run_time=1.5)
        self.caption("150°: same sizes as 30°, but cos is negative now.", wait=1.5)
        self.play(th.animate.set_value(np.radians(330)), run_time=2.5)
        self.caption("The quadrant decides the signs; the reference angle the sizes.", color=HI, wait=2.5)
        self.ending("Which quadrant is your angle in?")
