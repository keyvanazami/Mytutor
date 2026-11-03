import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "volume-disc-washer",
    "title": "Volumes of revolution: discs and washers",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 8: Applications of integration",
    "ced_topics": ["8.9", "8.10", "8.11", "8.12"],
    "concept": "volume of a solid of revolution: each slice spun around the axis is a disc of area πR² (or a washer πR² − πr²); integrate the slice areas along the axis",
    "description": "A thin strip under y = √x is spun round the x-axis into a disc of radius √x (drawn as a flattened ellipse); stacking discs gives V = π ∫₀⁴ (√x)² dx = 8π. A second curve inside makes a washer with a hole.",
    "tags": ["volume", "solid of revolution", "disc method", "disk method", "washer method", "rotate around the x-axis", "pi r squared", "outer radius", "inner radius"],
    "aliases": ["volume when the region is rotated", "disk washer", "revolve about the axis"],
    "example": "y = √x from 0 to 4 about the x-axis",
}


class VolumeDiscWasher(BoardScene):
    def construct(self):
        self.title("Discs and washers")
        ax, nums = board_axes((0, 4.5, 1), (-2.5, 2.5, 1), x_len=6.8, y_len=5, size=20)
        VGroup(ax, nums).shift(LEFT * 2.8 + DOWN * 0.3)
        f = np.sqrt
        g = ax.plot(f, x_range=[0, 4], color=C1, stroke_width=4)
        mirror = ax.plot(lambda x: -f(x), x_range=[0, 4], color=C1, stroke_width=2).set_stroke(opacity=0.4)
        self.play(Create(ax), FadeIn(nums), Create(g), run_time=1.5)
        x = 2.5
        strip = Rectangle(width=0.16, height=ax.c2p(0, f(x))[1] - ax.c2p(0, 0)[1], color=C3, fill_opacity=0.8, stroke_width=0)
        strip.move_to(ax.c2p(x, f(x) / 2))
        self.play(FadeIn(strip))
        self.caption("Take a thin strip from the axis up to the curve.")
        R = ax.c2p(0, f(x))[1] - ax.c2p(0, 0)[1]
        disc = Ellipse(width=0.5, height=2 * R, color=C3, fill_opacity=0.5).move_to(ax.c2p(x, 0))
        self.play(Create(mirror), ReplacementTransform(strip, disc), run_time=1.5)
        self.caption("Spin it around the x-axis: a disc of radius R = √x.")
        discs = VGroup(*[Ellipse(width=0.35, height=2 * (ax.c2p(0, f(t))[1] - ax.c2p(0, 0)[1]), color=C2,
                                 fill_opacity=0.25, stroke_width=1.5).move_to(ax.c2p(t, 0)) for t in np.arange(0.25, 4.01, 0.25)])
        self.play(LaggedStart(*[FadeIn(d) for d in discs], lag_ratio=0.1), run_time=2)
        panel = side_panel(T("disc area = π R²", MID), T("V = π ∫₀⁴ (√x)² dx = 8π", MID, HI),
                           T("washer: π(R² − r²)", MID, C3), T("R = outer, r = inner", SMALL, C3), center_x=4.3, width=4.6)
        self.play(Write(panel[0]))
        self.play(Write(panel[1]))
        self.caption("Stack all the discs: integrate πR² along the axis.")
        hole = Ellipse(width=0.5, height=R * 0.9, color=BOARD, fill_opacity=1, stroke_color=C4).move_to(disc)
        self.play(FadeIn(hole), Write(panel[2]), Write(panel[3]))
        self.caption("A hole in the middle? Subtract the inner disc: a washer.", color=HI, wait=2.5)
        self.ending("What are your outer and inner radii?")
