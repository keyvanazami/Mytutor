import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-c-work-variable-force",
    "title": "Work by a variable force: W = ∫F dx and F = −dU/dx",
    "courses": ["AP Physics C: Mechanics"],
    "unit": "Mech 3: Work, Energy, and Power",
    "ced_topics": ["3.2", "3.3"],
    "concept": "The work done by a force that changes with position is the area under its F-x graph, W = ∫F dx; for a conservative force the potential energy curve gives the force back as F = −dU/dx",
    "description": "Stretching a k = 200 N/m spring: on the left the applied force F = kx is graphed and the area under it fills as x grows to 0.3 m, a triangle worth ½(0.3)(60) = 9 J. On the right the spring's U(x) = ½kx² rises to 9 J, and a tangent line slides along it: its slope is kx, so the spring force is F = −dU/dx, pointing back toward x = 0.",
    "tags": ["work by variable force", "integral of force", "area under force position graph", "spring work", "F = -dU/dx", "potential energy curve", "Hooke's law work", "conservative force", "work integral", "physics C work"],
    "aliases": ["how do I find work when the force changes", "how do I get force from a potential energy graph", "why is spring energy one half k x squared"],
    "example": "k = 200 N/m stretched to 0.3 m: W = ∫kx dx = ½(200)(0.3²) = 9 J; slope of U at 0.3 m = 60 N, spring force −60 N",
}


class MechCWorkVariableForce(BoardScene):
    def construct(self):
        self.title("Work as area, force as slope")
        k = 200
        ax1, ex1 = board_axes((0, 0.3, 0.1), (0, 60, 20), x_len=4.6, y_len=3.2, x_label="x (m)", y_label="F (N)", size=20)
        VGroup(ax1, ex1).move_to([-3.6, 0.2, 0])
        ax2, ex2 = board_axes((0, 0.3, 0.1), (0, 9, 3), x_len=4.6, y_len=3.2, x_label="x (m)", y_label="U (J)", size=20)
        VGroup(ax2, ex2).move_to([3.1, 0.2, 0])
        F = ax1.plot(lambda x: k * x, x_range=[0, 0.3], color=C1, stroke_width=4)
        self.play(Create(ax1), FadeIn(ex1), run_time=0.8)
        self.play(Create(F))
        self.caption("Stretch a spring: the force grows, F = kx.", wait=1.0)
        xt = ValueTracker(0.001)
        area = always_redraw(lambda: ax1.get_area(F, x_range=[0, xt.get_value()], color=C2, opacity=0.5))
        wt = always_redraw(lambda: T(f"W = {0.5 * k * xt.get_value() ** 2:.1f} J", SMALL, C2).move_to(ax1.c2p(0.1, 48)))
        self.add(area, wt)
        self.play(xt.animate.set_value(0.3), run_time=2.4, rate_func=linear)
        f1 = T("W = ∫ F dx = ½ k x²", SMALL, C2).move_to([-3.4, -2.35, 0])
        self.play(Write(f1))
        self.caption("Work = area under F-x: ½ (0.3)(60) = 9 J.", wait=1.6)
        self.play(Create(ax2), FadeIn(ex2), run_time=0.8)
        U = ax2.plot(lambda x: 0.5 * k * x * x, x_range=[0, 0.3], color=C3, stroke_width=4)
        self.play(Create(U))
        self.caption("That work is stored as U = ½ k x².", wait=1.0)
        xs = ValueTracker(0.06)
        tan = always_redraw(lambda: tangent_line(ax2, lambda x: 0.5 * k * x * x, xs.get_value(), length=1.6, color=HI))
        dot = always_redraw(lambda: Dot(ax2.c2p(xs.get_value(), 0.5 * k * xs.get_value() ** 2), color=HI, radius=0.08))
        sl = always_redraw(lambda: T(f"slope = {k * xs.get_value():.0f} N", SMALL, HI).move_to(ax2.c2p(0.11, 7.6)))
        self.add(tan, dot, sl)
        self.play(xs.animate.set_value(0.27), run_time=2.4, rate_func=smooth)
        f2 = T("F_spring = − dU/dx = − kx", SMALL, C3).move_to([3.3, -2.35, 0])
        self.play(Write(f2))
        self.caption("Slope of U(x) gives the force: F = −dU/dx.", wait=1.6)
        self.caption("Minus sign: the force points downhill on U.", wait=1.4)
        self.ending("Do you need an area or a slope in your problem?")
