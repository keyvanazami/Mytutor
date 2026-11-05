import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-world-systems",
    "title": "Wallerstein's world-systems theory: core, semi-periphery, periphery",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 7: Industrial and Economic Development Patterns and Processes",
    "ced_topics": ["7.5", "7.6"],
    "concept": "World-systems theory treats the world economy as one interconnected system in which core countries (high-skill, high-wage, capital-intensive production) gain from trade with periphery countries (raw materials, low-wage labor), with semi-periphery countries in between; development depends on a country's position in the system, not just its own stage",
    "description": "Three concentric rings are drawn: core in the centre, semi-periphery around it, periphery outside, each with typical activities. Raw-material dots flow inward from the periphery to the core, manufactured goods and profits flow back out, and a larger share of value is shown piling up in the core. A semi-periphery country then shifts partway toward the core to show that positions can change (e.g. South Korea over recent decades).",
    "tags": ["world-systems theory", "Wallerstein", "core periphery", "semi-periphery", "dependency theory", "global inequality", "theories of development", "commodity dependence", "uneven development", "international division of labor"],
    "aliases": ["what is world systems theory", "core vs periphery countries", "what is a semi-periphery country"],
    "example": "periphery exports raw materials, core exports high-value goods; a semi-periphery country moving toward the core",
}


class HugeoWorldSystems(BoardScene):
    def construct(self):
        self.title("World-systems theory")
        c = np.array([-2.6, -0.1, 0])
        per = Circle(radius=2.6, color=C3, stroke_width=3).set_fill(C3, 0.18).move_to(c)
        semi = Circle(radius=1.7, color=HI, stroke_width=3).set_fill(HI, 0.18).move_to(c)
        core = Circle(radius=0.85, color=C1, stroke_width=3).set_fill(C1, 0.35).move_to(c)
        self.play(GrowFromCenter(per), GrowFromCenter(semi), GrowFromCenter(core), run_time=1)
        names = VGroup(T("core", SMALL, CHALK).move_to(c),
                       T("semi-periphery", 22, HI).move_to(c + UP * 1.27),
                       T("periphery", 22, C3).move_to(c + UP * 2.15))
        self.play(FadeIn(names))
        info = side_panel(T("core: high-tech, high wages", 24, C1),
                          T("semi-periphery: mix, industrializing", 24, HI),
                          T("periphery: raw materials, low wages", 24, C3),
                          center_x=3.9, width=5.0, top=2.5, buff=0.25)
        self.play(LaggedStart(*[FadeIn(i) for i in info], lag_ratio=0.3), run_time=1.2)
        self.caption("One world economy, three linked positions.", wait=0.8)
        angles = np.linspace(0, TAU, 9)[:-1] + 0.2
        raw = VGroup(*[Dot(c + 2.35 * np.array([np.cos(a), np.sin(a), 0]), radius=0.1, color=C3) for a in angles])
        self.play(FadeIn(raw), run_time=0.4)
        self.play(*[d.animate.move_to(c + 0.45 * np.array([np.cos(a), np.sin(a), 0])) for d, a in zip(raw, angles)], run_time=1.4)
        self.caption("Raw materials and cheap labor flow to the core.", color=C3, wait=0.8)
        goods = VGroup(*[Square(side_length=0.2, color=C1).set_fill(C1, 0.9).move_to(c + 0.45 * np.array([np.cos(a), np.sin(a), 0]))
                         for a in angles + 0.35])
        self.play(FadeIn(goods), FadeOut(raw), run_time=0.4)
        self.play(*[g.animate.move_to(c + 2.35 * np.array([np.cos(a), np.sin(a), 0])) for g, a in zip(goods, angles + 0.35)], run_time=1.4)
        self.caption("Pricier manufactured goods flow back out.", color=C1, wait=0.8)
        wealth = T("profits stay in the core", SMALL, C1).next_to(info, DOWN, buff=0.5)
        self.play(FadeOut(goods), FadeIn(wealth), core.animate.set_fill(C1, 0.75), run_time=0.8)
        self.caption("So the gap between them tends to persist.", wait=0.8)
        country = Dot(c + np.array([1.2, -0.75, 0]), radius=0.16, color=CHALK)
        cl = always_redraw(lambda: T("a rising country", 22, CHALK).next_to(country, RIGHT, buff=0.12))
        self.play(FadeIn(country), FadeIn(cl))
        self.play(country.animate.move_to(c + np.array([0.75, -0.35, 0])), run_time=1.2)
        self.caption("Positions can change: e.g. South Korea rose.", color=HI, wait=1.2)
        self.ending("Where does your country sit in the world system?")
