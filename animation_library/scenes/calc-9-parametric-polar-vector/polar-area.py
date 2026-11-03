import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "polar-area",
    "title": "Area in polar coordinates",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 9: Parametric equations, polar coordinates and vector-valued functions",
    "ced_topics": ["9.7", "9.8", "9.9"],
    "concept": "area of a polar region: thin pie-slice sectors of area ½ r² dθ add up to ½ ∫ r(θ)² dθ; for the region between two polar curves subtract ½(R² − r²)",
    "description": "The cardioid r = 1 + cos θ is swept out by thin sectors of angle dθ, each with area ½ r² dθ; adding them gives A = ½ ∫₀^{2π} (1 + cos θ)² dθ = 3π/2.",
    "tags": ["polar area", "polar coordinates", "sector", "one half r squared", "cardioid", "rose curve", "area between polar curves", "integral"],
    "aliases": ["area enclosed by a polar curve", "1/2 integral of r squared", "area inside the cardioid"],
    "example": "r = 1 + cos θ",
}


class PolarArea(BoardScene):
    def construct(self):
        self.title("Polar area: add up thin slices")
        plane = PolarPlane(radius_max=2.2, size=5.2, azimuth_step=12, radius_step=1,
                           background_line_style={"stroke_color": GREY_B, "stroke_opacity": 0.35}).shift(LEFT * 3.2 + DOWN * 0.3)
        r = lambda th: 1 + np.cos(th)
        curve = plane.plot_polar_graph(r, [0, TAU], color=C1, stroke_width=4)
        self.play(Create(plane), run_time=1)
        self.play(Create(curve), run_time=2)
        self.caption("r = 1 + cos θ: a cardioid.")
        def sector(a, da, col, op):
            pts = [plane.pr2pt(0, 0)] + [plane.pr2pt(r(th), th) for th in np.linspace(a, a + da, 8)]
            return Polygon(*pts, color=col, fill_opacity=op, stroke_width=1)
        one = sector(0.6, 0.25, C3, 0.8)
        self.play(FadeIn(one))
        panel = side_panel(T("thin slice ≈ sector", MID), T("area ≈ ½ r² dθ", MID, C3),
                           T("A = ½ ∫ r(θ)² dθ", BIG, HI), T("= ½ ∫₀^2π (1 + cos θ)² dθ = 3π/2", SMALL), center_x=3.6)
        self.play(Write(panel[0]), Write(panel[1]))
        self.caption("A slice of angle dθ is almost a circle sector: ½ r² dθ.")
        many = VGroup(*[sector(a, TAU / 36, C2 if i % 2 else C3, 0.45) for i, a in enumerate(np.linspace(0, TAU, 36, endpoint=False))])
        self.play(FadeOut(one), LaggedStart(*[FadeIn(s) for s in many], lag_ratio=0.05), run_time=2.5)
        self.play(Write(panel[2]))
        self.play(Write(panel[3]))
        self.caption("Pick θ limits that trace the region exactly once.", color=HI, wait=2.5)
        self.ending("What θ range traces your region once?")
