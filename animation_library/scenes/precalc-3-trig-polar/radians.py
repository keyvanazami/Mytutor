import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "radians",
    "title": "What a radian is",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 3: Trigonometric and polar functions",
    "ced_topics": ["P 3.2"],
    "concept": "one radian is the angle whose arc length equals the radius; a full turn is 2π radians = 360°, so degrees × π/180 gives radians",
    "description": "A radius-length piece of string is bent onto the circle to mark one radian; about 6.28 of them fit around, so 360° = 2π; then 180° = π and 90° = π/2 conversions.",
    "tags": ["radians", "degrees", "convert degrees to radians", "arc length", "2 pi", "angle measure", "pi radians"],
    "aliases": ["why is 180 degrees pi", "degrees to radians", "what is one radian"],
    "example": "360° = 2π, 90° = π/2",
}


class Radians(BoardScene):
    def construct(self):
        self.title("One radian: arc = radius")
        c = LEFT * 2.6 + DOWN * 0.3
        R = 2.0
        circ = Circle(radius=R, color=GREY_B).move_to(c)
        rad = Line(c, c + RIGHT * R, color=C3, stroke_width=6)
        self.play(Create(circ), Create(rad))
        self.caption("Take a string as long as the radius…", wait=0.5)
        string = rad.copy()
        arc = Arc(radius=R, start_angle=0, angle=1, arc_center=c, color=C3, stroke_width=8)
        self.play(string.animate.move_to(c + RIGHT * R + UP * 1).rotate(PI / 2), run_time=1)
        self.play(ReplacementTransform(string, arc), run_time=1.2)
        ang = Arc(radius=0.5, start_angle=0, angle=1, arc_center=c, color=HI)
        lab = T("1 rad ≈ 57°", MID, HI).next_to(ang, RIGHT, buff=0.15).shift(UP * 0.2)
        self.play(Create(ang), Write(lab), Create(Line(c, c + R * np.array([np.cos(1), np.sin(1), 0]), color=C3, stroke_width=3)))
        self.caption("…bend it round the circle: that angle is 1 radian.")
        arcs = VGroup(*[Arc(radius=R, start_angle=k, angle=min(1, TAU - k), arc_center=c, color=[C2, C3][k % 2], stroke_width=8)
                        for k in range(1, 7)])
        self.play(LaggedStart(*[Create(a) for a in arcs], lag_ratio=0.4), run_time=3)
        self.caption("About 6.28 of them go round: 2π radians = 360°.")
        panel = side_panel(T("360° = 2π", BIG, HI), T("180° = π", MID), T("90° = π/2", MID), T("degrees × π/180", MID, C2), center_x=4.2, width=4.4)
        self.play(Write(panel))
        self.caption("Radians measure angle by arc length.", color=HI, wait=2.5)
        self.ending("Multiply your degrees by π/180.")
