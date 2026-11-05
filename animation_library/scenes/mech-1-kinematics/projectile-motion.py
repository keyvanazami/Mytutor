import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "projectile-motion",
    "title": "Projectile motion: horizontal and vertical are independent",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 1: Kinematics",
    "ced_topics": ["1.5"],
    "concept": "A projectile's horizontal velocity stays constant while its vertical velocity changes by g every second; the two motions share only the time",
    "description": "A ball launched at 10 m/s across and 15 m/s up leaves a dot every half second: the horizontal arrows stay the same length, the vertical arrow shrinks by 10 m/s each second, is zero at the top and points down after.",
    "tags": ["projectile motion", "two-dimensional motion", "horizontal velocity constant", "vertical acceleration g", "launch angle", "time of flight", "range", "velocity components", "free fall"],
    "aliases": ["why is horizontal velocity constant", "how to split a projectile into x and y", "ball thrown off a cliff"],
    "example": "launch 10 m/s across, 15 m/s up, g = 10 m/s²",
}


class ProjectileMotion(BoardScene):
    def construct(self):
        self.title("Projectile motion")
        ax, extras = board_axes((0, 32, 5), (0, 13, 5), x_len=9.0, y_len=4.0, x_label="x (m)", y_label="y (m)", size=18)
        VGroup(ax, extras).shift(DOWN * 0.15 + LEFT * 1.6)
        self.play(Create(ax), FadeIn(extras), run_time=0.8)
        vx, vy0, g = 10, 15, 10
        ts = [0.5 * i for i in range(6)]
        dots, hs, vs = VGroup(), VGroup(), VGroup()
        for t in ts:
            p = ax.c2p(vx * t, vy0 * t - g * t * t / 2)
            dots.add(Dot(p, color=CHALK, radius=0.07))
            hs.add(Arrow(p, p + RIGHT * 0.9, buff=0, color=C1, stroke_width=5, max_tip_length_to_length_ratio=0.3))
            vy = vy0 - g * t
            if abs(vy) > 1e-9:
                vs.add(Arrow(p, p + UP * vy * 0.06 * 1.8, buff=0, color=C2, stroke_width=5, max_tip_length_to_length_ratio=0.3))
        path = ax.plot(lambda x: vy0 * x / vx - g * (x / vx) ** 2 / 2, x_range=[0, 30], color=GREY_A, stroke_width=2)
        self.play(Create(path), LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.15), run_time=1.6)
        self.caption("A dot every half second.", wait=0.8)
        self.play(LaggedStart(*[GrowArrow(a) for a in hs], lag_ratio=0.1), run_time=1.2)
        self.caption("Across: the same 10 m/s the whole time.", color=C1, wait=1.4)
        self.play(LaggedStart(*[GrowArrow(a) for a in vs], lag_ratio=0.1), run_time=1.2)
        self.caption("Up and down: changes by 10 m/s every second.", color=C2, wait=1.4)
        top = Circle(radius=0.25, color=C3).move_to(dots[3])
        self.play(Create(top))
        self.caption("At the top only the vertical part is zero.", wait=1.6)
        panel = side_panel(T("x = 10 t", SMALL, C1), T("vy = 15 − 10 t", SMALL, C2), T("same t in both", SMALL, HI),
                           center_x=5.4, width=2.8, top=2.6)
        self.play(Write(panel))
        self.caption("Split it into two motions joined only by time.", wait=1.6)
        self.ending("Which motion tells you the time in your problem?")
