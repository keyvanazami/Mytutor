import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-demographic-transition",
    "title": "The demographic transition model",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 3: Populations",
    "ced_topics": ["3.9", "3.8"],
    "concept": "As a country develops, the death rate falls first (better food, medicine, sanitation) and the birth rate falls later (education, women's access to jobs and family planning), so population grows fastest in the gap between them and levels off when both are low",
    "description": "Birth rate and death rate lines are drawn across four stage bands while a population curve rises underneath: in stage 1 both rates are high, in stage 2 the death rate drops and the gap (shaded) makes population surge, in stage 3 the birth rate falls, and in stage 4 both are low and population levels off.",
    "tags": ["demographic transition", "birth rate", "death rate", "crude birth rate", "crude death rate", "preindustrial", "transitional", "industrial", "postindustrial", "population growth rate"],
    "aliases": ["what are the stages of the demographic transition", "why does population grow in stage 2", "what stage is a developed country in"],
    "example": "rates per 1000 people per year: stage 1 both about 40; stage 4 both about 10",
}


class EnvsciDemographicTransition(BoardScene):
    def construct(self):
        self.title("Demographic transition")
        ax, _ = board_axes((0, 8, 1), (0, 50, 10), x_len=10.6, y_len=4.4, numbers=False, x_label="", y_label="")
        ax.move_to([0.3, 0.05, 0])
        ylabs = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(0, v), LEFT, buff=0.1) for v in (10, 20, 30, 40, 50)])
        yl = T("per 1000 per year", 22, GREY_A).next_to(ax.c2p(0, 50), RIGHT, buff=0.2).shift(UP * 0.1)
        xl = T("time →", 22, GREY_A).next_to(ax.x_axis.get_end(), UP, buff=0.15).shift(LEFT * 0.4)
        bands, names = VGroup(), VGroup()
        stage_names = ["1 preindustrial", "2 transitional", "3 industrial", "4 postindustrial"]
        for k in range(4):
            if k:
                bands.add(DashedLine(ax.c2p(2 * k, 0), ax.c2p(2 * k, 50), color=GREY_B, stroke_width=2))
            names.add(T(stage_names[k], 22, CHALK).move_to(ax.c2p(2 * k + 1, 0) + DOWN * 0.3))
        self.play(Create(ax), FadeIn(ylabs), FadeIn(yl), FadeIn(xl), Create(bands), run_time=1)

        def sig(x, a, b, c, w):
            return a + (b - a) / (1 + np.exp(-(x - c) / w))
        birth = lambda x: sig(x, 42, 12, 4.6, 0.55)
        death = lambda x: sig(x, 40, 10, 2.6, 0.45)

        def grown(x):
            xs = np.linspace(0, x, 120)
            return np.trapezoid([birth(s) - death(s) for s in xs], xs) if x > 0 else 0.0
        total = grown(8)

        def pop(x):  # cumulative growth (birth − death), scaled into the plot
            return 5 + 38 * grown(x) / total

        t = ValueTracker(0.01)
        cb = always_redraw(lambda: ax.plot(birth, x_range=[0, t.get_value()], color=C1, stroke_width=5))
        cd = always_redraw(lambda: ax.plot(death, x_range=[0, t.get_value()], color=C3, stroke_width=5))
        cp = always_redraw(lambda: ax.plot(pop, x_range=[0, t.get_value(), 0.1], color=HI, stroke_width=4))
        gap = always_redraw(lambda: ax.get_area(ax.plot(birth, x_range=[0, 8]), x_range=[0, t.get_value()],
                                                bounded_graph=ax.plot(death, x_range=[0, 8]), color=GREEN_B, opacity=0.35))
        leg = VGroup(T("birth rate", 24, C1), T("death rate", 24, C3), T("population", 24, HI)).arrange(RIGHT, buff=0.5)
        leg.move_to([1.2, 2.55, 0])
        self.add(gap, cb, cd, cp)
        self.play(FadeIn(leg), FadeIn(names[0]), t.animate.set_value(2), run_time=2, rate_func=linear)
        self.caption("Stage 1: births and deaths both high.", wait=0.4)
        self.play(FadeIn(names[1]), t.animate.set_value(4), run_time=2, rate_func=linear)
        self.caption("Stage 2: death rate drops first: the gap = growth.", color=GREEN_B, wait=0.4)
        self.play(FadeIn(names[2]), t.animate.set_value(6), run_time=2, rate_func=linear)
        self.caption("Stage 3: birth rate falls; growth slows.", color=C1, wait=0.4)
        self.play(FadeIn(names[3]), t.animate.set_value(8), run_time=2, rate_func=linear)
        self.caption("Stage 4: both low, population levels off.", color=HI, wait=1.6)
        self.ending("Which stage matches the rates in your problem?")
