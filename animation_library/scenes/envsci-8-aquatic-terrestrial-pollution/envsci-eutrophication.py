import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-eutrophication",
    "title": "Eutrophication and dead zones",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 8: Aquatic and Terrestrial Pollution",
    "ced_topics": ["8.5"],
    "concept": "Extra nitrogen and phosphorus (from fertilizer runoff or sewage) cause an algal bloom; when the algae die, decomposing bacteria use up the dissolved oxygen, creating a hypoxic dead zone where fish die",
    "description": "Fertilizer runoff from a farm field flows into a lake: N and P dots enter, a green algae layer thickens on the surface and blocks light, then the algae die and sink, bacteria multiply as they decompose them, a dissolved-oxygen meter falls from 8 mg/L to below 2 mg/L, and the fish turn over and float: a dead zone.",
    "tags": ["eutrophication", "algal bloom", "dead zone", "hypoxia", "dissolved oxygen", "nitrogen and phosphorus", "fertilizer runoff", "decomposition by bacteria", "Gulf of Mexico dead zone", "nonpoint source pollution"],
    "aliases": ["what is eutrophication", "how does fertilizer cause a dead zone", "why does dissolved oxygen drop after an algal bloom"],
    "example": "dissolved oxygen falls from 8 mg/L to under 2 mg/L (hypoxic)",
}


class EnvsciEutrophication(BoardScene):
    def construct(self):
        self.title("Eutrophication")
        field = Polygon([-6.6, 1.0, 0], [-3.4, 1.0, 0], [-2.6, 0.4, 0], [-6.6, 0.4, 0], stroke_color=GREY_B, fill_color="#7a5230", fill_opacity=0.9)
        crops = VGroup(*[Line([x, 1.0, 0], [x, 1.45, 0], color=C2, stroke_width=4) for x in np.linspace(-6.3, -3.8, 8)])
        fl = T("farm field", 22, CHALK).move_to([-5.0, 1.75, 0])
        water = Rectangle(width=8.8, height=2.9, stroke_width=0, fill_color=BLUE_E, fill_opacity=0.8).move_to([2.0, -1.0, 0])
        bank = Polygon([-6.6, 0.4, 0], [-2.6, 0.4, 0], [-2.4, -2.45, 0], [-6.6, -2.45, 0], stroke_width=0, fill_color="#5a4a35", fill_opacity=0.9)
        fish = VGroup(*[VGroup(Ellipse(width=0.5, height=0.24, color=HI, fill_opacity=1),
                               Triangle(color=HI, fill_opacity=1).scale(0.12).rotate(-PI / 2).shift(LEFT * 0.3)).move_to(p)
                        for p in ([0.0, -1.2, 0], [1.6, -1.9, 0], [3.0, -1.0, 0], [4.6, -1.7, 0])])
        self.play(FadeIn(field), FadeIn(crops), FadeIn(fl), FadeIn(bank), FadeIn(water), FadeIn(fish), run_time=1)

        # dissolved oxygen meter
        do = ValueTracker(8.0)
        mx = 5.9
        frame = Rectangle(width=0.5, height=2.4, stroke_color=CHALK, stroke_width=2).move_to([mx, 1.35, 0])
        fill = always_redraw(lambda: Rectangle(width=0.5, height=2.4 * do.get_value() / 10, stroke_width=0,
                                               fill_color=(C1 if do.get_value() > 4 else RED_C), fill_opacity=0.85)
                             .align_to(frame, DOWN).set_x(mx))
        read = always_redraw(lambda: T(f"O₂ {do.get_value():.1f} mg/L", 22, CHALK).next_to(frame, LEFT, buff=0.15).align_to(frame, UP))
        self.play(FadeIn(frame), FadeIn(fill), FadeIn(read), run_time=0.5)
        self.caption("A healthy lake: plenty of dissolved oxygen.", color=C1, wait=0.3)

        rng = np.random.default_rng(2)
        nut = VGroup(*[T(str(rng.choice(["N", "P"])), 22, C2).move_to([-3.6 + rng.uniform(-0.6, 0.4), 0.7 + rng.uniform(-0.1, 0.2), 0]) for _ in range(8)])
        self.play(FadeIn(nut), run_time=0.4)
        self.play(LaggedStart(*[n.animate.move_to([rng.uniform(-1.6, 3.5), rng.uniform(-2.0, -0.5), 0]) for n in nut], lag_ratio=0.08), run_time=1.4)
        self.caption("Fertilizer runoff adds nitrogen and phosphorus.", color=C2, wait=0.3)
        algae = Rectangle(width=8.8, height=0.08, stroke_width=0, fill_color=GREEN_C, fill_opacity=0.95).move_to([2.0, 0.41, 0])
        thick = Rectangle(width=8.8, height=0.5, stroke_width=0, fill_color=GREEN_C, fill_opacity=0.95).move_to([2.0, 0.2, 0])
        self.add(algae)
        self.play(Transform(algae, thick), FadeOut(nut), run_time=1.2)
        self.caption("Algal bloom: algae explode and block sunlight.", color=GREEN_C, wait=0.3)

        dead = VGroup(*[Dot([x, 0.1, 0], radius=0.08, color=GREEN_E) for x in np.linspace(-2.0, 6.0, 14)])
        self.add(dead)
        self.play(algae.animate.set_fill(GREEN_E, 0.7),
                  LaggedStart(*[d.animate.move_to([d.get_x() + rng.uniform(-0.2, 0.2), -2.3, 0]) for d in dead], lag_ratio=0.05),
                  run_time=1.4)
        bact = VGroup(*[Dot([x, -2.3 + rng.uniform(0, 0.35), 0], radius=0.05, color=C4) for x in np.linspace(-1.8, 6.0, 30)])
        self.play(FadeIn(bact, lag_ratio=0.05), do.animate.set_value(1.5), run_time=2)
        self.caption("Bacteria decompose dead algae and use up O₂.", color=C4, wait=0.3)
        self.play(*[f.animate.rotate(PI).set_color(GREY_B).shift(UP * (-0.2 - f.get_y())) for f in fish], run_time=1.2)
        dz = T("dead zone (hypoxic)", MID, RED_C).move_to([2.0, -1.0, 0])
        self.play(FadeIn(dz), run_time=0.5)
        self.caption("Below about 2 mg/L, fish suffocate: a dead zone.", color=RED_C, wait=1.4)
        self.ending("What added the nutrients in your example?")
