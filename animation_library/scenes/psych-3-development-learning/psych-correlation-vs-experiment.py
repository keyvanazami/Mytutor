import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "psych-correlation-vs-experiment",
    "title": "Correlation vs causation: why experiments use random assignment",
    "courses": ["AP Psychology"],
    "unit": "Psych 3: Development and Learning",
    "ced_topics": ["3.1"],
    "concept": "A correlation shows two variables move together but cannot show cause, because a third variable may drive both; an experiment manipulates the independent variable and uses random assignment to make groups equivalent, so a difference in the dependent variable can be attributed to the manipulation",
    "description": "A scatterplot shows ice cream sales and drownings rising together (positive correlation); a 'hot weather' box then appears with arrows to both, the third variable. Next, 16 participants are randomly shuffled into an experimental group (gets the independent variable) and a control group, and their scores on the dependent variable are compared.",
    "tags": ["correlation vs causation", "third variable problem", "random assignment", "experiment", "independent variable", "dependent variable", "control group", "experimental group", "confounding variable", "research methods"],
    "aliases": ["does correlation prove causation", "why do experiments use random assignment", "what is a third variable"],
    "example": "ice cream sales vs drownings (third variable: hot weather); 16 participants randomly assigned to 2 groups",
}


class PsychCorrelationVsExperiment(BoardScene):
    def construct(self):
        self.title("Correlation vs experiment")
        ax = Axes(x_range=[0, 10, 1], y_range=[0, 10, 1], x_length=5.0, y_length=4.0,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.18,
                               "include_ticks": False})
        ax.move_to([-3.4, -0.2, 0])
        xl = T("ice cream sales", 22, GREY_A).next_to(ax.x_axis, DOWN, buff=0.15)
        yl = T("drownings", 22, GREY_A).rotate(PI / 2).next_to(ax.y_axis, LEFT, buff=0.15)
        rng = np.random.default_rng(7)
        xs = np.linspace(1, 9, 14)
        pts = VGroup(*[Dot(ax.c2p(x, 0.8 * x + 0.8 + rng.normal(0, 0.8)), radius=0.08, color=C1) for x in xs])
        self.play(Create(ax), FadeIn(xl), FadeIn(yl), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(p, scale=0.5) for p in pts], lag_ratio=0.08), run_time=1.2)
        trend = Line(ax.c2p(0.5, 1.2), ax.c2p(9.5, 8.4), color=C1, stroke_width=3)
        self.play(Create(trend))
        self.caption("They rise together: a positive correlation.", wait=0.8)
        heat = box("hot weather", C3, size=SMALL).move_to([3.4, 1.4, 0])
        a1 = box("more ice cream", C1, size=22).move_to([1.8, -0.8, 0])
        a2 = box("more swimming,\nmore drownings", C1, size=22).move_to([5.0, -0.8, 0])
        self.play(FadeIn(heat, shift=DOWN * 0.2))
        self.play(GrowArrow(link(heat, a1, color=C3)), GrowArrow(link(heat, a2, color=C3)), FadeIn(a1), FadeIn(a2))
        no = T("ice cream does not cause drowning", SMALL, RED).move_to([3.4, -2.3, 0])
        self.play(FadeIn(no))
        self.caption("A third variable can cause both. No proof of cause.", color=C3, wait=1.2)

        self.clear_board()
        people = VGroup(*[Circle(radius=0.2, color=CHALK, stroke_width=3).set_fill(GREY_B, 0.6) for _ in range(16)])
        people.arrange_in_grid(2, 8, buff=0.35).move_to([0, 1.9, 0])
        self.play(LaggedStart(*[FadeIn(p) for p in people], lag_ratio=0.04), run_time=0.8)
        left_lab = T("experimental group", SMALL, C3).move_to([-3.4, 0.6, 0])
        right_lab = T("control group", SMALL, C1).move_to([3.4, 0.6, 0])
        order = rng.permutation(16)
        targets = []
        for k, idx in enumerate(order):
            side = -3.4 if k < 8 else 3.4
            j = k % 8
            targets.append((idx, [side - 1.2 + 0.8 * (j % 4), -0.2 - 0.6 * (j // 4), 0], C3 if k < 8 else C1))
        self.caption("Random assignment: chance decides each group.", wait=0.2)
        self.play(FadeIn(left_lab), FadeIn(right_lab))
        self.play(*[people[i].animate.move_to(p).set_fill(c, 0.6) for i, p, c in targets], run_time=1.6)
        self.caption("So the groups start out alike on average.", wait=0.8)
        iv = T("gets the IV (e.g. new study method)", 22, C3).move_to([-3.4, -1.7, 0])
        plac = T("no treatment / placebo", 22, C1).move_to([3.4, -1.7, 0])
        self.play(FadeIn(iv), FadeIn(plac))
        bar_l = Rectangle(width=2.6, height=0.32, stroke_width=0, fill_color=C3, fill_opacity=0.8)
        bar_r = Rectangle(width=1.7, height=0.32, stroke_width=0, fill_color=C1, fill_opacity=0.8)
        bar_l.move_to([-3.4, -2.35, 0]); bar_r.move_to([3.4, -2.35, 0])
        bar_l.align_to([-4.7, 0, 0], LEFT); bar_r.align_to([2.1, 0, 0], LEFT)
        dv = T("DV score", 22, GREY_A).move_to([0, -2.35, 0])
        self.play(GrowFromEdge(bar_l, LEFT), GrowFromEdge(bar_r, LEFT), FadeIn(dv), run_time=1)
        self.caption("Only the IV differs, so it caused the DV gap.", color=HI, wait=1.4)
        self.ending("Was your study a correlation or an experiment?")
