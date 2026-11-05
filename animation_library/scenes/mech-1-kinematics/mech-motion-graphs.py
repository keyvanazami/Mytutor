import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-motion-graphs",
    "title": "Velocity-time graphs: slope is acceleration, area is displacement",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 1: Kinematics",
    "ced_topics": ["1.2", "1.3"],
    "concept": "On a velocity-time graph the slope is the acceleration and the area between the graph and the time axis is the displacement",
    "description": "A car speeds up from rest at 2 m/s² for 3 s and then cruises at 6 m/s for 2 s. As the car moves along a track, the area under its v-t graph fills in step with its position: the triangle gives 9 m, the rectangle 12 m, 21 m in all. The slope of the first segment is 6/3 = 2 m/s².",
    "tags": ["velocity time graph", "v-t graph", "area under velocity graph", "displacement from graph", "slope of velocity graph", "acceleration from graph", "motion graphs", "kinematics graphs", "uniform acceleration"],
    "aliases": ["how do I get displacement from a velocity graph", "what does the slope of a v-t graph mean", "area under a velocity time graph"],
    "example": "0 to 6 m/s in 3 s (a = 2 m/s²), then 6 m/s for 2 s: Δx = 9 + 12 = 21 m",
}


def v_of(t):
    return 2 * t if t <= 3 else 6.0


def x_of(t):
    return t * t if t <= 3 else 9 + 6 * (t - 3)


class MechMotionGraphs(BoardScene):
    def construct(self):
        self.title("Reading a velocity-time graph")
        # track with a car at the top
        x0, x1 = -6.0, 0.6
        track = Line([x0 - 0.3, 2.05, 0], [x1 + 0.4, 2.05, 0], color=GREY_B, stroke_width=3)
        ticks = VGroup(*[T(f"{d}", 18, GREY_A).move_to([x0 + (x1 - x0) * d / 21, 1.8, 0]) for d in (0, 9, 21)])
        tk = ValueTracker(0)
        car = always_redraw(lambda: block(0.7, 0.4, "", C3).move_to(
            [x0 + (x1 - x0) * x_of(tk.get_value()) / 21, 2.3, 0]))
        ax, extras = board_axes((0, 5, 1), (0, 8, 2), x_len=6.0, y_len=3.4, x_label="t (s)", y_label="v (m/s)", size=20)
        VGroup(ax, extras).move_to([-3.0, -0.6, 0])
        graph = VGroup(Line(ax.c2p(0, 0), ax.c2p(3, 6), color=C1, stroke_width=5),
                       Line(ax.c2p(3, 6), ax.c2p(5, 6), color=C1, stroke_width=5))
        self.play(Create(track), FadeIn(ticks), FadeIn(car), Create(ax), FadeIn(extras), run_time=1.0)
        self.play(Create(graph), run_time=1.0)

        def area():
            t = max(tk.get_value(), 0.01)
            pts = [ax.c2p(0, 0)] + [ax.c2p(s, v_of(s)) for s in np.linspace(0, t, 40)] + [ax.c2p(t, 0)]
            return Polygon(*pts, stroke_width=0, fill_color=C2, fill_opacity=0.45)

        shade = always_redraw(area)
        dist = always_redraw(lambda: T(f"Δx = {x_of(tk.get_value()):.0f} m", MID, C2).move_to([4.1, 2.0, 0]))
        self.add(shade, dist)
        self.caption("The car moves while the area fills in.", wait=0.2)
        self.play(tk.animate.set_value(3), run_time=2.0, rate_func=linear)
        tri = T("½ · 3 · 6 = 9 m", SMALL, C2).move_to(ax.c2p(2.2, 2.0))
        self.play(FadeIn(tri))
        self.play(tk.animate.set_value(5), run_time=1.6, rate_func=linear)
        rect = T("2 · 6 = 12 m", SMALL, C2).move_to(ax.c2p(4.0, 3.0))
        self.play(FadeIn(rect))
        self.caption("Area under v-t = displacement: 9 + 12 = 21 m.", wait=1.8)
        rise = DashedLine(ax.c2p(3, 0), ax.c2p(3, 6), color=C3, stroke_width=3)
        run = Line(ax.c2p(0, 0), ax.c2p(3, 0), color=C3, stroke_width=6)
        self.play(Create(rise), Create(run))
        panel = side_panel(T("slope = rise / run", SMALL, C3), T("= 6 / 3 = 2 m/s²", SMALL, C3),
                           T("slope = acceleration", SMALL, HI), T("area = displacement", SMALL, C2),
                           center_x=4.1, width=4.6, top=1.3)
        self.play(Write(panel), run_time=1.4)
        self.caption("Slope of v-t = acceleration: 2 m/s².", wait=1.8)
        self.caption("Flat part: zero slope, so zero acceleration.", wait=1.8)
        self.ending("Is your question about slope or area?")
