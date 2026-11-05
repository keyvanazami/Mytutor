import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-hadley-cells",
    "title": "Hadley cells: why rainforests sit at the equator and deserts at 30°",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 4: Earth Systems and Resources",
    "ced_topics": ["4.5", "4.8"],
    "concept": "The sun heats the equator most, so warm moist air rises there, cools and rains; the dry air flows poleward and sinks near 30° latitude, making deserts, then returns along the surface as the trade winds, which the Coriolis effect turns to blow from the east",
    "description": "A side view from 30°S to 30°N: the sun warms the equator, air parcels rise and rain falls from clouds over the tropical rainforest, the air moves poleward high up, sinks at 30° where desert labels appear, and flows back toward the equator along the ground as the trade winds. Dots circle both loops to show the convection cells.",
    "tags": ["Hadley cell", "global wind patterns", "atmospheric circulation", "convection cell", "trade winds", "Coriolis effect", "deserts at 30 degrees", "tropical rainforest", "intertropical convergence zone", "rising air cools"],
    "aliases": ["why are deserts at 30 degrees latitude", "what causes the trade winds", "how does a Hadley cell work"],
    "example": "rising air at 0°, sinking dry air at 30°N and 30°S",
}


class EnvsciHadleyCells(BoardScene):
    def construct(self):
        self.title("Hadley cells")
        gy, ty = -1.7, 1.5
        ground = Line([-6.4, gy, 0], [6.4, gy, 0], color=GREY_B, stroke_width=4)
        lat = VGroup(*[T(s, 24, GREY_A).move_to([x, gy - 0.35, 0]) for x, s in ((-5.4, "30°S"), (0, "0° equator"), (5.4, "30°N"))])
        sun = VGroup(Circle(radius=0.32, color=HI, fill_opacity=1),
                     *[Line(ORIGIN, RIGHT * 0.22, color=HI).shift(RIGHT * 0.42).rotate(a, about_point=ORIGIN) for a in np.linspace(0, TAU, 9)[:-1]])
        sun.move_to([0, 2.45, 0])
        self.play(Create(ground), FadeIn(lat), FadeIn(sun), run_time=1)
        heat = VGroup(*[Arrow([x * 0.5, 2.0, 0], [x * 0.5, gy + 0.15, 0], buff=0, color=HI, stroke_width=3,
                              max_tip_length_to_length_ratio=0.08) for x in (-1, 0, 1)])
        self.play(LaggedStart(*[GrowArrow(a) for a in heat], lag_ratio=0.2), run_time=0.8)
        self.caption("The sun heats the equator most.", color=HI, wait=0.4)
        self.play(FadeOut(heat), run_time=0.4)

        def loop(sign):
            pts = [[0.35 * sign, gy + 0.25, 0], [0.35 * sign, ty, 0], [5.2 * sign, ty, 0], [5.2 * sign, gy + 0.25, 0]]
            return VMobject().set_points_as_corners([*pts, [0.35 * sign, gy + 0.25, 0]])

        cells = VGroup()
        for sign in (1, -1):
            up = Arrow([0.35 * sign, gy + 0.3, 0], [0.35 * sign, ty, 0], buff=0, color=RED_C, stroke_width=6)
            aloft = Arrow([0.6 * sign, ty + 0.05, 0], [5.0 * sign, ty + 0.05, 0], buff=0, color=GREY_A, stroke_width=5)
            down = Arrow([5.2 * sign, ty - 0.05, 0], [5.2 * sign, gy + 0.3, 0], buff=0, color=C1, stroke_width=6)
            back = Arrow([5.0 * sign, gy + 0.3, 0], [0.7 * sign, gy + 0.3, 0], buff=0, color=C2, stroke_width=5)
            cells.add(VGroup(up, aloft, down, back))
        self.play(GrowArrow(cells[0][0]), GrowArrow(cells[1][0]), run_time=1)
        cloud = VGroup(*[Circle(radius=r, color=GREY_A, fill_opacity=0.9).shift(RIGHT * dx + UP * dy)
                         for r, dx, dy in ((0.32, -0.35, 0), (0.42, 0.1, 0.1), (0.3, 0.55, 0))]).move_to([0, 2.0, 0])
        rain = VGroup(*[Line([x, 1.6, 0], [x - 0.08, 1.3, 0], color=C1, stroke_width=3) for x in np.linspace(-0.6, 0.6, 5)])
        self.play(ReplacementTransform(sun, cloud), FadeIn(rain, shift=DOWN * 0.3), run_time=0.8)
        rf = T("rainforest", 24, C2).move_to([0, -2.45, 0])
        self.play(FadeIn(rf), lat[1].animate.shift(UP * 0.0), run_time=0.3)
        self.caption("Warm, moist air rises, cools, and drops its rain.", color=C1, wait=0.4)
        self.play(*[GrowArrow(c[1]) for c in cells], run_time=0.9)
        self.play(*[GrowArrow(c[2]) for c in cells], run_time=0.9)
        des = VGroup(*[T("desert", 24, C3).move_to([5.4 * s, gy - 0.75, 0]) for s in (1, -1)])
        self.play(FadeIn(des), run_time=0.4)
        self.caption("Dry air sinks near 30°: the world's deserts.", color=C3, wait=0.4)
        self.play(*[GrowArrow(c[3]) for c in cells], run_time=0.9)
        tw = VGroup(*[T("trade winds", 22, C2).move_to([2.7 * s, gy + 0.6, 0]) for s in (1, -1)])
        self.play(FadeIn(tw), run_time=0.4)
        self.caption("Surface air flows back: the trade winds.", color=C2, wait=0.3)
        dots = VGroup()
        anims = []
        for sign in (1, -1):
            path = loop(sign)
            for k in range(3):
                d = Dot(color=HI, radius=0.09)
                dots.add(d)
                start = k / 3
                anims.append(UpdateFromAlphaFunc(d, lambda m, a, p=path, s=start: m.move_to(p.point_from_proportion((s + a) % 1))))
        self.add(dots)
        self.play(*anims, run_time=3, rate_func=linear)
        self.caption("Coriolis turns them to blow from the east.", wait=1.2)
        self.ending("Is the air rising or sinking at your latitude?")
