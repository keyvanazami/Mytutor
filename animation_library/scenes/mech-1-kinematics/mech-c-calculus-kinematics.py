import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-c-calculus-kinematics",
    "title": "Kinematics with calculus: v = dx/dt and Δx = ∫v dt",
    "courses": ["AP Physics C: Mechanics"],
    "unit": "Mech 1: Kinematics",
    "ced_topics": ["1.2", "1.3"],
    "concept": "Velocity is the derivative of position and acceleration the derivative of velocity; integrating velocity over time gives the displacement",
    "description": "For x(t) = t³ − 6t² + 9t a tangent line slides along the position graph while the velocity graph v = 3t² − 12t + 9 is traced underneath from its slope. Where the tangent is flat (t = 1 s and 3 s) the velocity crosses zero and the object turns around. Then the area under v(t) from 0 to 4 s is shaded, positive and negative parts, giving Δx = 4 m.",
    "tags": ["v = dx/dt", "derivative of position", "integral of velocity", "calculus kinematics", "turning point velocity zero", "displacement integral", "acceleration derivative", "position function", "physics C kinematics"],
    "aliases": ["how do I find velocity from a position function", "when does the particle change direction", "how do I get displacement by integrating velocity"],
    "example": "x(t) = t³ − 6t² + 9t m: v = 3t² − 12t + 9, a = 6t − 12, turns at t = 1 s and 3 s, Δx(0→4 s) = 4 m",
}


def xf(t):
    return t ** 3 - 6 * t ** 2 + 9 * t


def vf(t):
    return 3 * t ** 2 - 12 * t + 9


class MechCCalculusKinematics(BoardScene):
    def construct(self):
        self.title("Position, velocity and calculus")
        ax1, ex1 = board_axes((0, 4, 1), (0, 4, 2), x_len=6.2, y_len=1.9, x_label="t", y_label="x (m)", size=18)
        VGroup(ax1, ex1).move_to([-2.9, 1.65, 0])
        ax2, ex2 = board_axes((0, 4, 1), (-4, 10, 4), x_len=6.2, y_len=2.5, x_label="t", y_label="v (m/s)", size=18)
        VGroup(ax2, ex2).move_to([-2.9, -1.3, 0])
        VGroup(ax2, ex2).shift((ax1.c2p(0, 0)[0] - ax2.c2p(0, 0)[0]) * RIGHT)
        xg = ax1.plot(xf, x_range=[0, 4], color=C1, stroke_width=4)
        self.play(Create(ax1), FadeIn(ex1), Create(ax2), FadeIn(ex2), run_time=1.0)
        self.play(Create(xg), run_time=1.0)
        panel = side_panel(T("x = t³ − 6t² + 9t", SMALL, C1), T("v = dx/dt", SMALL, C2), T("= 3t² − 12t + 9", SMALL, C2),
                           T("a = dv/dt = 6t − 12", SMALL, C4), center_x=4.3, width=4.4, top=2.6, buff=0.3)
        self.play(Write(panel[0]))
        self.caption("Velocity is the slope of x(t): v = dx/dt.", wait=0.3)
        tk = ValueTracker(0.02)
        tan = always_redraw(lambda: tangent_line(ax1, xf, tk.get_value(), length=1.6, color=C3))
        trace = always_redraw(lambda: ax2.plot(vf, x_range=[0, tk.get_value()], color=C2, stroke_width=4))
        dot = always_redraw(lambda: Dot(ax2.c2p(tk.get_value(), vf(tk.get_value())), color=C3, radius=0.08))
        self.add(tan, trace, dot)
        self.play(Write(panel[1:3]), tk.animate.set_value(4), run_time=4.0, rate_func=linear)
        self.remove(tan, dot)
        marks = VGroup()
        for t in (1, 3):
            marks.add(Dot(ax1.c2p(t, xf(t)), color=HI, radius=0.09), Dot(ax2.c2p(t, 0), color=HI, radius=0.09))
        self.play(FadeIn(marks))
        self.caption("Flat tangent at t = 1 s and 3 s: v = 0, it turns.", wait=1.8)
        vg = ax2.plot(vf, x_range=[0, 4], color=C2, stroke_width=4)
        self.add(vg)
        self.remove(trace)
        pos = ax2.get_area(vg, x_range=[0, 1], color=C2, opacity=0.4)
        neg = ax2.get_area(vg, x_range=[1, 3], color=C3, opacity=0.4)
        pos2 = ax2.get_area(vg, x_range=[3, 4], color=C2, opacity=0.4)
        self.play(FadeIn(pos), FadeIn(neg), FadeIn(pos2))
        res = side_panel(T("Δx = ∫ v dt (0 to 4)", SMALL, HI), T("= 4 − 4 + 4 = 4 m", SMALL, HI),
                         center_x=4.3, width=4.4, top=-0.6, buff=0.25)
        self.play(Write(res))
        self.caption("Area under v(t), with sign, gives Δx = 4 m.", wait=1.8)
        self.play(Write(panel[3]))
        self.caption("Differentiate once more for acceleration.", wait=1.5)
        self.ending("Do you need to differentiate or integrate here?")
