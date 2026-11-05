import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "psych-action-potential",
    "title": "The action potential: how a neuron fires",
    "courses": ["AP Psychology"],
    "unit": "Psych 1: Biological Bases of Behavior",
    "ced_topics": ["1.3"],
    "concept": "When a neuron's membrane is depolarized to threshold, sodium ions rush in and potassium ions flow out, producing an all-or-none electrical spike that travels down the axon",
    "description": "An axon is drawn with the membrane-potential graph below it: at rest the inside sits at −70 mV, a stimulus pushes it to the −55 mV threshold, Na⁺ arrows point inward as the graph spikes to about +40 mV (depolarization), K⁺ arrows point outward as it falls back past rest (repolarization, brief hyperpolarization), and the yellow active zone slides down the axon toward the terminal.",
    "tags": ["action potential", "neural firing", "resting potential", "threshold", "depolarization", "repolarization", "all-or-none principle", "sodium potassium ions", "refractory period", "axon"],
    "aliases": ["how does a neuron fire", "what is an action potential", "what does all or none mean for neurons"],
    "example": "resting −70 mV, threshold −55 mV, peak about +40 mV",
}


class PsychActionPotential(BoardScene):
    def construct(self):
        self.title("The action potential")
        # axon
        y0, h = 1.9, 0.8
        top = Line([-5.6, y0 + h / 2, 0], [5.0, y0 + h / 2, 0], color=GREY_A, stroke_width=4)
        bot = Line([-5.6, y0 - h / 2, 0], [5.0, y0 - h / 2, 0], color=GREY_A, stroke_width=4)
        soma = Circle(radius=0.75, color=GREY_A, stroke_width=4).move_to([-6.1, y0, 0])
        term = T("terminal →", 22, GREY_A).next_to(top, RIGHT, buff=0.1).shift(DOWN * 0.4)
        axon_lab = T("axon", SMALL, GREY_A).next_to(top, UP, buff=0.12).shift(RIGHT * 1.5)
        signs = VGroup(*[T("−", 26, C1).move_to([x, y0, 0]) for x in np.arange(-4.8, 4.6, 0.9)])
        self.play(Create(soma), Create(top), Create(bot), FadeIn(term), FadeIn(axon_lab), run_time=1)
        self.play(FadeIn(signs), run_time=0.5)

        # graph
        ax = Axes(x_range=[0, 6, 1], y_range=[-90, 50, 10], x_length=8.4, y_length=3.2,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": False, "include_ticks": False})
        ax.move_to([0.3, -1.1, 0])
        ax.x_axis.set_opacity(0)
        base = Line(ax.c2p(0, -90), ax.c2p(6, -90), color=GREY_B, stroke_width=2)
        ylab = T("mV", 22, GREY_A).next_to(ax.c2p(0, 50), RIGHT, buff=0.15)
        tlab = T("time", 22, GREY_A).next_to(ax.c2p(6, -90), DOWN, buff=0.1)
        refs = VGroup()
        for v, txt, col in [(40, "+40", C3), (-55, "−55 threshold", HI), (-70, "−70 rest", C1)]:
            refs.add(DashedLine(ax.c2p(0, v), ax.c2p(6, v), color=col, stroke_width=1.5, stroke_opacity=0.6))
            refs.add(T(txt, 20, col).next_to(ax.c2p(0, v), LEFT, buff=0.1))
        self.play(Create(ax), Create(base), FadeIn(ylab), FadeIn(tlab), FadeIn(refs), run_time=0.8)

        pts = [(0, -70), (1.0, -70), (1.4, -60), (1.6, -55), (1.85, 0), (2.1, 40), (2.35, 0), (2.6, -60),
               (2.9, -82), (3.4, -78), (4.0, -71), (6.0, -70)]
        def seg(a, b):
            m = VMobject(color=CHALK, stroke_width=4)
            m.set_points_smoothly([ax.c2p(*p) for p in pts[a:b + 1]])
            return m
        rest = seg(0, 1)
        self.play(Create(rest), run_time=0.8)
        self.caption("At rest the inside is about −70 mV.", wait=1.0)

        rise = seg(1, 3)
        self.play(Create(rise), run_time=0.8)
        self.caption("A stimulus reaches threshold: −55 mV.", color=HI, wait=0.8)

        x_act = -3.6
        zone = Rectangle(width=1.2, height=h - 0.05, stroke_width=0, fill_color=HI, fill_opacity=0.35).move_to([x_act, y0, 0])
        na = VGroup(*[Arrow([x_act + dx, y0 + 1.15, 0], [x_act + dx, y0 + 0.25, 0], buff=0, color=C3, stroke_width=5,
                            max_tip_length_to_length_ratio=0.3) for dx in (-0.3, 0.3)])
        na_lab = T("Na⁺ in", SMALL, C3).next_to(na, LEFT, buff=0.1)
        spike = seg(3, 5)
        plus = VGroup(*[T("+", 26, C3).move_to(s) for s in signs[1:3]])
        self.play(FadeIn(zone), GrowArrow(na[0]), GrowArrow(na[1]), FadeIn(na_lab),
                  ReplacementTransform(signs[1:3], plus), Create(spike), run_time=1.2)
        self.caption("Na⁺ rushes in: depolarization to about +40 mV.", color=C3, wait=1.0)

        k = VGroup(*[Arrow([x_act + dx, y0 - 0.25, 0], [x_act + dx, y0 - 1.0, 0], buff=0, color=C2, stroke_width=5,
                           max_tip_length_to_length_ratio=0.3) for dx in (-0.3, 0.3)])
        k_lab = T("K⁺ out", SMALL, C2).next_to(k, LEFT, buff=0.1)
        fall = seg(5, len(pts) - 1)
        minus = VGroup(*[T("−", 26, C1).move_to(s) for s in plus])
        self.play(GrowArrow(k[0]), GrowArrow(k[1]), FadeIn(k_lab), Create(fall),
                  ReplacementTransform(plus, minus), run_time=1.4)
        self.caption("K⁺ flows out: back down, briefly below rest.", color=C2, wait=1.0)

        self.play(FadeOut(na), FadeOut(na_lab), FadeOut(k), FadeOut(k_lab), run_time=0.4)
        self.play(zone.animate.move_to([4.0, y0, 0]), run_time=2.2, rate_func=linear)
        self.caption("The spike travels down the axon to the terminal.", wait=0.8)
        box_ = SurroundingRectangle(VGroup(spike), color=HI, buff=0.1)
        self.play(Create(box_))
        self.caption("All-or-none: same size spike, or no spike at all.", color=HI, wait=1.4)
        self.ending("Which step of neural firing is your question about?")
