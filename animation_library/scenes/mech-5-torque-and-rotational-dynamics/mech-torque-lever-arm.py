import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-torque-lever-arm",
    "title": "Torque and the lever arm: τ = rF sinθ",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 5: Torque and Rotational Dynamics",
    "ced_topics": ["5.3"],
    "concept": "Torque measures how well a force turns an object about a pivot: τ = rF sinθ, which is the force times the lever arm, the perpendicular distance from the pivot to the force's line of action",
    "description": "A 20 N pull acts on the end of a 1.0 m bar hinged at its left end. As the pull swings from perpendicular (θ = 90°) to 30° and then along the bar (θ = 0°), its dashed line of action and the yellow lever arm from the pivot are redrawn: the lever arm shrinks from 1.0 m to 0.5 m to 0, and the torque readout drops from 20 N·m to 10 N·m to 0.",
    "tags": ["torque", "lever arm", "moment arm", "tau = r F sin theta", "line of action", "perpendicular distance", "pivot", "rotational effect of force", "wrench", "door hinge"],
    "aliases": ["what is a lever arm", "why push a door far from the hinge", "how does the angle change torque"],
    "example": "20 N on the end of a 1.0 m bar: 90° → 20 N·m, 30° → 10 N·m, 0° → 0",
}


class MechTorqueLeverArm(BoardScene):
    def construct(self):
        self.title("Torque: force × lever arm")
        O = np.array([-5.0, 0.2, 0])
        L = 5.0
        tip = O + RIGHT * L
        bar = Rectangle(width=L, height=0.22, stroke_color=C1, stroke_width=3, fill_color=C1, fill_opacity=0.4).move_to(O + RIGHT * L / 2)
        piv = VGroup(Triangle(color=GREY_A, fill_opacity=0.6).scale(0.25).move_to(O + DOWN * 0.3), Dot(O, color=CHALK, radius=0.08))
        rl = T("r = 1.0 m", SMALL, C1).next_to(bar, UP, buff=0.15).shift(LEFT * 0.6)
        self.play(FadeIn(bar), FadeIn(piv), FadeIn(rl), run_time=0.8)
        th = ValueTracker(90)

        def d():
            a = th.get_value() * DEGREES
            return np.array([np.cos(a), np.sin(a), 0])

        force = always_redraw(lambda: vec(tip, tip + d() * 2.0, C3, stroke_width=7))
        fl = always_redraw(lambda: T("20 N", SMALL, C3).next_to(tip + d() * 2.0, UP if th.get_value() > 20 else DOWN, buff=0.12))
        line = always_redraw(lambda: DashedLine(tip + d() * (min(-5 * d()[0], 0) - 0.7), tip, color=GREY_A, stroke_width=2)
                             if th.get_value() > 5 else DashedLine(O + LEFT * 0.4, tip, color=GREY_A, stroke_width=2))

        def arm():
            dd = d()
            foot = tip + dd * np.dot(O - tip, dd)
            if np.linalg.norm(foot - O) < 0.02:
                return VGroup()
            return Line(O, foot, color=HI, stroke_width=6)

        lever = always_redraw(arm)
        tau = always_redraw(lambda: T(f"τ = {20 * np.sin(th.get_value() * DEGREES):.0f} N·m", MID, HI).move_to([4.6, 1.9, 0]))
        ang = always_redraw(lambda: T(f"θ = {th.get_value():.0f}°", SMALL, C3).move_to([4.6, 1.1, 0]))
        self.play(GrowArrow(force), FadeIn(fl))
        self.caption("Pull at 90°: the whole force turns the bar.", wait=0.2)
        self.play(FadeIn(tau), FadeIn(ang), Create(line), Create(lever))
        self.wait(1.2)
        f = side_panel(T("τ = r F sinθ", MID, CHALK), T("= F × lever arm", SMALL, HI), center_x=4.6, width=3.8, top=0.4, buff=0.25)
        self.play(Write(f))
        self.play(th.animate.set_value(30), run_time=2.2)
        self.caption("At 30° the lever arm is only 1.0 × sin30° = 0.5 m.", wait=1.8)
        self.caption("Torque = 20 N × 0.5 m = 10 N·m.", wait=1.2)
        self.play(th.animate.set_value(0), run_time=1.8)
        self.caption("Pull along the bar: line through the pivot, τ = 0.", wait=1.6)
        self.ending("What is the lever arm of the force in your problem?")
