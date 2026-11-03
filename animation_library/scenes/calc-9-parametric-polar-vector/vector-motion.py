import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "vector-motion",
    "title": "Motion in the plane: velocity vectors and speed",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 9: Parametric equations, polar coordinates and vector-valued functions",
    "ced_topics": ["9.4", "9.5", "9.6"],
    "concept": "vector-valued motion: position ⟨x(t), y(t)⟩, velocity ⟨x′(t), y′(t)⟩ is tangent to the path, speed is its length √(x′² + y′²), and distance travelled is the integral of speed",
    "description": "A particle moves around an ellipse x = 3cos t, y = 2sin t; its velocity arrow stays tangent, splits into x and y components, and its length (the speed) is computed; total distance is the integral of speed.",
    "tags": ["vector-valued function", "velocity vector", "speed", "particle motion in the plane", "position vector", "acceleration vector", "distance traveled", "components"],
    "aliases": ["speed of the particle at time t", "magnitude of velocity", "total distance in the plane"],
    "example": "x = 3cos t, y = 2sin t",
}


class VectorMotion(BoardScene):
    def construct(self):
        self.title("Velocity vectors and speed")
        ax = Axes(x_range=[-4, 4, 1], y_range=[-3, 3, 1], x_length=6.4, y_length=4.8,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(LEFT * 3 + DOWN * 0.3)
        X = lambda t: 3 * np.cos(t)
        Y = lambda t: 2 * np.sin(t)
        path = ax.plot_parametric_curve(lambda t: [X(t), Y(t)], t_range=[0, TAU], color=C1, stroke_width=3)
        self.play(Create(ax), Create(path), run_time=1.5)
        t = ValueTracker(0.4)
        def vel():
            tv = t.get_value()
            p = np.array(ax.c2p(X(tv), Y(tv)))
            vx, vy = -3 * np.sin(tv), 2 * np.cos(tv)
            q = np.array(ax.c2p(X(tv) + vx * 0.5, Y(tv) + vy * 0.5))
            comp = VGroup(DashedLine(p, [q[0], p[1], 0], color=C2), DashedLine([q[0], p[1], 0], q, color=C4))
            return VGroup(comp, Arrow(p, q, buff=0, color=C3, stroke_width=5), Dot(p, color=HI))
        v = always_redraw(vel)
        read = always_redraw(lambda: side_panel(
            T("v = ⟨x′(t), y′(t)⟩", MID, C3),
            T(f"= ⟨{-3 * np.sin(t.get_value()):+.2f}, {2 * np.cos(t.get_value()):+.2f}⟩", MID, C3),
            T(f"speed = √(x′² + y′²) = {np.hypot(3 * np.sin(t.get_value()), 2 * np.cos(t.get_value())):.2f}", MID, HI),
            center_x=3.6))
        self.add(v, read)
        self.caption("The velocity arrow is always tangent to the path.", wait=0.2)
        self.play(t.animate.set_value(0.4 + PI), run_time=5, rate_func=linear)
        self.caption("Its length is the speed: fastest on the narrow ends.", wait=1.5)
        dist = side_panel(T("distance = ∫ speed dt", MID, C2), top=-0.8, center_x=3.6)
        self.play(Write(dist))
        self.caption("Add up speed over time for the distance travelled.", color=HI, wait=2.5)
        self.ending("What are x′(t) and y′(t) at your time?")
