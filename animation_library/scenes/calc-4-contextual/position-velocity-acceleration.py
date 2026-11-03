import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "position-velocity-acceleration",
    "title": "Position, velocity and acceleration",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 4: Contextual applications of differentiation",
    "ced_topics": ["4.2", "8.2"],
    "concept": "straight-line motion: velocity is the derivative of position, acceleration the derivative of velocity; the particle turns when velocity changes sign; speeding up when v and a share a sign",
    "description": "A particle moves on a number line with s(t) = t³ − 6t² + 9t; its velocity arrow shrinks, flips at t = 1 and t = 3 when v = 0, while graphs of s and v show the turning points.",
    "tags": ["position", "velocity", "acceleration", "particle motion", "rectilinear motion", "speed", "speeding up", "slowing down", "changes direction"],
    "aliases": ["when does the particle change direction", "is the particle speeding up", "motion along a line"],
    "example": "s(t) = t³ − 6t² + 9t",
}


class PositionVelocityAcceleration(BoardScene):
    def construct(self):
        self.title("Position → velocity → acceleration")
        s = lambda t: t ** 3 - 6 * t ** 2 + 9 * t
        v = lambda t: 3 * t ** 2 - 12 * t + 9
        line = NumberLine(x_range=[-1, 6, 1], length=8, color=GREY_B, include_numbers=False).shift(UP * 1.6)
        nl = VGroup(*[T(str(k), SMALL, GREY_A).next_to(line.n2p(k), DOWN, buff=0.12) for k in range(-1, 7)])
        ax = Axes(x_range=[0, 4.2, 1], y_range=[-4, 10, 2], x_length=7, y_length=3,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(DOWN * 1.5)
        sg = ax.plot(s, x_range=[0, 4.1], color=C1, stroke_width=3)
        vg = ax.plot(v, x_range=[0, 4.1], color=C3, stroke_width=3)
        leg = VGroup(T("s(t)", SMALL, C1), T("v(t) = s′(t)", SMALL, C3)).arrange(DOWN, aligned_edge=LEFT).next_to(ax, RIGHT, buff=0.3)
        self.play(Create(line), FadeIn(nl), Create(ax), Create(sg), Create(vg), FadeIn(leg), run_time=2)
        t = ValueTracker(0)
        dot = always_redraw(lambda: Dot(line.n2p(s(t.get_value())), color=HI, radius=0.12))
        arrow = always_redraw(lambda: Arrow(line.n2p(s(t.get_value())) + UP * 0.45,
                                            line.n2p(s(t.get_value())) + UP * 0.45 + RIGHT * 0.12 * v(t.get_value()) + RIGHT * 1e-3,
                                            buff=0, color=C3, stroke_width=5, max_tip_length_to_length_ratio=0.3))
        cursor = always_redraw(lambda: DashedLine(ax.c2p(t.get_value(), -4), ax.c2p(t.get_value(), 10), color=HI, stroke_width=2))
        clock = always_redraw(lambda: T(f"t = {t.get_value():.1f}", SMALL, HI).to_corner(UR, buff=0.4).shift(DOWN * 0.6))
        self.add(cursor, dot, arrow, clock)
        self.caption("Velocity arrow = s′(t): direction and speed.", wait=0.2)
        self.play(t.animate.set_value(1), run_time=2.5, rate_func=linear)
        self.caption("v = 0 at t = 1: the particle stops and turns around.", wait=1.2)
        self.play(t.animate.set_value(3), run_time=3, rate_func=linear)
        self.caption("v = 0 again at t = 3: it turns back.", wait=1.2)
        self.play(t.animate.set_value(4), run_time=1.5, rate_func=linear)
        self.caption("Speeding up when v and a = v′ have the same sign.", color=HI, wait=2.5)
        self.ending("Where does your velocity change sign?")
