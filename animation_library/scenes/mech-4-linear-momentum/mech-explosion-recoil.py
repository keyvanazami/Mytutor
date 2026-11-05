import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-explosion-recoil",
    "title": "Explosions and recoil: total momentum stays zero",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 4: Linear Momentum",
    "ced_topics": ["4.1", "4.3"],
    "concept": "When objects at rest push apart with only internal forces, their momenta are equal and opposite so the total stays zero, the lighter piece moves faster, and the center of mass of the system does not move",
    "description": "A 1 kg cart and a 3 kg cart sit together at rest with a compressed spring between them. When it is released the 1 kg cart goes left at 6 m/s and the 3 kg cart right at 2 m/s; their momentum arrows are the same length in opposite directions (6 kg·m/s each), and a marker for the system's center of mass stays fixed while the carts spread apart.",
    "tags": ["conservation of momentum", "explosion", "recoil", "internal forces", "center of mass velocity", "momentum zero", "equal and opposite momentum", "gun recoil", "carts pushing apart", "system momentum"],
    "aliases": ["why does a gun recoil", "how do I solve an explosion momentum problem", "does the center of mass move in an explosion"],
    "example": "1 kg and 3 kg carts at rest push apart: 1 kg at 6 m/s left, 3 kg at 2 m/s right; 1(−6) + 3(2) = 0",
}


class MechExplosionRecoil(BoardScene):
    def construct(self):
        self.title("Pushing apart from rest")
        y = 0.6
        track = Line([-6.5, y - 0.45, 0], [6.5, y - 0.45, 0], color=GREY_B, stroke_width=3)
        x1_0, x2_0 = 0.2, 2.25
        t = ValueTracker(0)
        s = 0.35  # screen units per metre
        a = always_redraw(lambda: block(1.0, 0.8, "1 kg", C1).move_to([x1_0 - 6 * s * t.get_value(), y, 0]))
        b = always_redraw(lambda: block(1.5, 0.9, "3 kg", C4).move_to([x2_0 + 2 * s * t.get_value(), y + 0.05, 0]))
        spr = always_redraw(lambda: spring(a.get_right(), b.get_left(), coils=4, width=0.15) if t.get_value() < 0.02 else VMobject())
        xcm = (1 * x1_0 + 3 * x2_0) / 4
        cm = VGroup(Triangle(color=HI, fill_opacity=1).scale(0.15).rotate(0).move_to([xcm, y - 0.75, 0]),
                    T("center of mass", 22, HI).move_to([xcm, y - 1.15, 0]))
        self.play(Create(track), FadeIn(a), FadeIn(b), run_time=0.8)
        self.add(spr)
        self.play(FadeIn(cm))
        self.caption("At rest: total momentum is zero.", wait=1.2)
        self.play(t.animate.set_value(1.3), run_time=2.4, rate_func=linear)
        pa = always_redraw(lambda: vec(a.get_top() + UP * 0.35, a.get_top() + UP * 0.35 + LEFT * 6 * 0.2, C1, "p = 6 kg·m/s", 24, label_dir=UP))
        pb = always_redraw(lambda: vec(b.get_top() + UP * 0.35, b.get_top() + UP * 0.35 + RIGHT * 6 * 0.2, C4, "p = 6 kg·m/s", 24, label_dir=UP))
        self.play(FadeIn(pa), FadeIn(pb))
        self.caption("Equal and opposite momenta: 1 × 6 = 3 × 2.", wait=1.6)
        panel = VGroup(T("before: p = 0", SMALL), T("after: 1(−6) + 3(+2) = 0", SMALL, HI)).arrange(DOWN, buff=0.2)
        panel.move_to([0.5, -1.9, 0])
        self.play(Write(panel))
        self.caption("The lighter cart moves 3 times faster.", wait=1.0)
        self.play(t.animate.set_value(2.0), run_time=1.0, rate_func=linear)
        self.play(Indicate(cm, color=WHITE))
        self.caption("Center of mass stays put: internal forces only.", wait=1.6)
        self.ending("What is the total momentum before in your problem?")
