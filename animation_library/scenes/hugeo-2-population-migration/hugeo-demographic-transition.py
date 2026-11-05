import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-demographic-transition",
    "title": "The demographic transition model, stage by stage",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 2: Population and Migration Patterns and Processes",
    "ced_topics": ["2.5"],
    "concept": "As countries develop, death rates fall first (better food, sanitation, medicine) and birth rates fall later (urbanization, education and jobs for women, contraception); the gap between them is the rate of natural increase, which is largest in stages 2 and 3",
    "description": "Birth-rate and death-rate lines (per 1,000 people) are drawn across five stages: both high in stage 1, the death rate drops in stage 2 while births stay high, births fall in stage 3, both are low in stage 4, and in stage 5 births dip below deaths. The gap between the lines is shaded as natural increase, and a dashed total-population curve climbs fastest in stages 2-3, levels off in 4 and dips in 5.",
    "tags": ["demographic transition model", "DTM", "birth rate", "death rate", "natural increase rate", "stage 2 death rate falls", "stage 3 birth rate falls", "stage 5 population decline", "CBR CDR", "population growth"],
    "aliases": ["what happens in each stage of the demographic transition model", "why does the death rate fall before the birth rate", "what stage is a country in"],
    "example": "CBR about 40 and CDR about 38 in stage 1; both near 10 in stage 4; CBR below CDR in stage 5",
}


def smooth(xs, ys):
    def f(x):
        if x <= xs[0]:
            return ys[0]
        for i in range(len(xs) - 1):
            if x <= xs[i + 1]:
                t = (x - xs[i]) / (xs[i + 1] - xs[i])
                t = t * t * (3 - 2 * t)
                return ys[i] + (ys[i + 1] - ys[i]) * t
        return ys[-1]
    return f


class HugeoDemographicTransition(BoardScene):
    def construct(self):
        self.title("Demographic transition model")
        ax = Axes(x_range=[0, 10, 2], y_range=[0, 50, 10], x_length=10.4, y_length=4.2,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": False, "include_ticks": False})
        ax.move_to([0.4, -0.45, 0])
        yl = T("per 1,000 people", 22, GREY_A).next_to(ax.c2p(0, 50), UP, buff=0.1).shift(RIGHT * 0.6)
        nums = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(0, v), LEFT, buff=0.1) for v in (10, 20, 30, 40)])
        divs = VGroup(*[DashedLine(ax.c2p(x, 0), ax.c2p(x, 50), color=GREY_D, stroke_width=1.5) for x in (2, 4, 6, 8)])
        stages = VGroup(*[T(str(k + 1), SMALL, GREY_A).move_to(ax.c2p(2 * k + 1, 47)) for k in range(5)])
        st_lab = T("stage", 22, GREY_A).next_to(stages[0], LEFT, buff=0.15)
        self.play(Create(ax), FadeIn(yl), FadeIn(nums), Create(divs), FadeIn(stages), FadeIn(st_lab), run_time=1)
        br = smooth([0, 3.2, 7.2, 8.6, 10], [40, 40, 14, 12, 9])
        dr = smooth([0, 1.6, 5.4, 8.2, 10], [37, 36, 11, 10, 11])
        dr1 = lambda x: dr(x) + (2.5 * np.sin(5 * x) if x < 1.8 else 0)
        bl = ax.plot(br, x_range=[0, 10], color=C3, stroke_width=5)
        dl = ax.plot(dr1, x_range=[0, 10], color=C1, stroke_width=5)
        blab = T("birth rate", SMALL, C3).next_to(ax.c2p(10, 9), UR, buff=0.05).shift(DOWN * 0.1 + LEFT * 0.4)
        dlab = T("death rate", SMALL, C1).next_to(ax.c2p(10, 11), UP, buff=0.35).shift(LEFT * 0.4)
        ni = ax.get_area(bl, x_range=[1.5, 8.5], bounded_graph=dl, color=C2, opacity=0.35)
        blab.next_to(ax.c2p(1, 40), UP, buff=0.12)
        dlab.next_to(ax.c2p(1, 31), DOWN, buff=0.12)
        pieces = []
        caps = [("Stage 1: births and deaths both high.", CHALK),
                ("Stage 2: death rate falls (food, medicine).", C1),
                ("Stage 3: birth rate falls (cities, women's education).", C3),
                ("Stage 4: both low; growth slows.", CHALK),
                ("Stage 5: births below deaths; decline.", C4)]
        for k in range(5):
            b = ax.plot(br, x_range=[2 * k, 2 * k + 2], color=C3, stroke_width=5)
            d = ax.plot(dr1, x_range=[2 * k, 2 * k + 2], color=C1, stroke_width=5)
            anims = [Create(b), Create(d), stages[k].animate.set_color(HI)]
            if k > 0:
                anims.append(stages[k - 1].animate.set_color(GREY_A))
            if k == 0:
                anims += [FadeIn(blab), FadeIn(dlab)]
            self.play(*anims, run_time=1.0)
            pieces += [b, d]
            self.caption(caps[k][0], color=caps[k][1], wait=0.9)
        self.play(FadeIn(ni), stages[4].animate.set_color(GREY_A))
        nil = T("natural increase", SMALL, C2).move_to(ax.c2p(7.0, 38))
        nar = Arrow(nil.get_bottom() + LEFT * 0.4, ax.c2p(4.6, 22), buff=0.1, color=C2, stroke_width=4)
        self.play(FadeIn(nil), GrowArrow(nar))
        self.caption("The gap between them is natural increase.", color=C2, wait=1.0)
        pop = ax.plot(smooth([0, 1.5, 6.5, 8.8, 10], [4, 4.5, 30, 34, 33]), x_range=[0, 10], color=CHALK, stroke_width=3)
        popd = DashedVMobject(pop, num_dashes=50)
        pl = T("total population", 22, CHALK).next_to(ax.c2p(9.0, 33.5), DOWN, buff=0.15)
        self.play(Create(popd), FadeIn(pl), run_time=1.4)
        self.caption("Population grows fastest in stages 2 and 3.", wait=1.2)
        self.ending("Which stage do your country's rates match?")
