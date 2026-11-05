import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-thermal-inversion",
    "title": "Thermal inversion traps air pollution",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 7: Atmospheric Pollution",
    "ced_topics": ["7.3"],
    "concept": "Normally air gets cooler with height, so warm polluted air near the ground rises and disperses; in a thermal inversion a warm layer sits above cooler surface air, the rising air stops at that lid, and pollutants are trapped near the ground",
    "description": "Left: a graph of altitude against temperature; right: a city in a valley with a smokestack. In the normal case the temperature line slopes cooler with height and smoke dots rise out of the top of the picture. Then the line bends so a warm layer sits above cool air, a red band labelled warm layer appears over the valley, and new smoke dots rise only to the band and spread out under it.",
    "tags": ["thermal inversion", "temperature inversion", "air pollution trapped", "smog", "warm air layer", "valley city", "dispersion of pollutants", "atmospheric stability", "Los Angeles smog", "health effects"],
    "aliases": ["what is a thermal inversion", "why do inversions trap pollution", "how does temperature change with height normally"],
    "example": "valley city; warm lid about 1 km up",
}


class EnvsciThermalInversion(BoardScene):
    def construct(self):
        self.title("Thermal inversion")
        ax = Axes(x_range=[0, 10, 2], y_range=[0, 10, 2], x_length=3.6, y_length=4.4,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.18,
                               "include_numbers": False, "include_ticks": False}).move_to([-4.6, -0.1, 0])
        xl = T("temperature", 22, GREY_A).next_to(ax.x_axis, DOWN, buff=0.15)
        yl = T("height", 22, GREY_A).next_to(ax.y_axis.get_end(), RIGHT, buff=0.12)
        valley = Polygon([-1.6, 1.0, 0], [0.4, -1.9, 0], [4.8, -1.9, 0], [6.6, 0.8, 0], [6.6, -2.4, 0], [-1.6, -2.4, 0],
                         stroke_color=GREY_B, fill_color="#5a4a35", fill_opacity=0.9)
        city = VGroup(*[Rectangle(width=0.35, height=h, stroke_width=1, stroke_color=GREY_A, fill_color=GREY_D, fill_opacity=1)
                        .move_to([1.0 + 0.45 * i, -1.9 + h / 2, 0]) for i, h in enumerate((0.6, 0.9, 0.5, 1.1, 0.7))])
        stack = Rectangle(width=0.25, height=1.1, stroke_color=GREY_A, fill_color=GREY_B, fill_opacity=1).move_to([3.9, -1.35, 0])
        self.play(Create(ax), FadeIn(xl), FadeIn(yl), FadeIn(valley), FadeIn(city), FadeIn(stack), run_time=1)

        normal = ax.plot_line_graph([8, 2], [0.3, 9.5], add_vertex_dots=False, line_color=C1, stroke_width=5)
        self.play(Create(normal), run_time=0.8)
        self.caption("Normally, air cools as you go up.", color=C1, wait=0.3)
        top = stack.get_top()
        rng = np.random.default_rng(7)

        def puffs(n):
            return VGroup(*[Dot(top + RIGHT * rng.uniform(-0.05, 0.05), radius=0.09, color=GREY_A) for _ in range(n)])

        p1 = puffs(10)
        self.add(p1)
        self.play(LaggedStart(*[d.animate.move_to([3.9 + rng.uniform(-2.5, 2.5), 3.4, 0]).set_opacity(0) for d in p1],
                              lag_ratio=0.08), run_time=2.2)
        self.caption("Warm polluted air rises and spreads out.", wait=0.4)

        inv = ax.plot_line_graph([4, 2.5, 7.5, 3], [0.3, 3.2, 5.2, 9.5], add_vertex_dots=False, line_color=C3, stroke_width=5)
        band = Rectangle(width=8.2, height=0.6, stroke_width=0, fill_color=RED_C, fill_opacity=0.45).move_to([2.5, 1.2, 0])
        bl = T("warm layer", SMALL, CHALK).move_to(band)
        cool = T("cool air", SMALL, C1).move_to([0.2, 0.2, 0])
        self.play(ReplacementTransform(normal, inv), run_time=1)
        self.caption("Inversion: a warm layer sits on cool air.", color=C3, wait=0.2)
        self.play(FadeIn(band), FadeIn(bl), FadeIn(cool), run_time=0.6)
        p2 = puffs(16)
        self.add(p2)
        self.play(LaggedStart(*[d.animate.move_to([3.9 + rng.uniform(-3.0, 2.4), rng.uniform(0.0, 0.8), 0]) for d in p2],
                              lag_ratio=0.06), run_time=2.6)
        self.caption("Rising air hits the lid: smog is trapped below.", color=RED_C, wait=1.6)
        self.ending("Where is the warm layer in your example?")
