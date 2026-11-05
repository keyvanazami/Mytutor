import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "psych-general-adaptation-syndrome",
    "title": "Selye's general adaptation syndrome: alarm, resistance, exhaustion",
    "courses": ["AP Psychology"],
    "unit": "Psych 5: Mental and Physical Health",
    "ced_topics": ["5.1"],
    "concept": "Under prolonged stress the body passes through three phases: alarm (a brief dip then a sympathetic fight-or-flight surge), resistance (resources stay mobilized above normal), and exhaustion (resources run out, raising vulnerability to illness)",
    "description": "A curve of the body's ability to resist stress is traced against time with a dashed 'normal' line: when a long-lasting stressor (weeks of exams and a part-time job) begins, the curve dips briefly and then surges (alarm, stress hormones released), stays high on a plateau (resistance), and finally drops below normal (exhaustion, illness more likely). Each phase is shaded and labelled as the curve passes through it.",
    "tags": ["general adaptation syndrome", "Hans Selye", "alarm reaction", "resistance stage", "exhaustion stage", "stress response", "fight or flight", "health psychology", "chronic stress", "cortisol"],
    "aliases": ["what are the three stages of the general adaptation syndrome", "what happens to the body under long term stress", "Selye GAS stages"],
    "example": "weeks of exams plus a part-time job as a long-lasting stressor",
}


class PsychGeneralAdaptationSyndrome(BoardScene):
    def construct(self):
        self.title("General adaptation syndrome")
        ax = Axes(x_range=[0, 10, 1], y_range=[0, 10, 1], x_length=10.6, y_length=3.9,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.16,
                               "include_ticks": False})
        ax.move_to([0.3, -0.2, 0])
        yl = T("resistance to stress", 22, GREY_A).next_to(ax.c2p(0, 10), RIGHT, buff=0.15)
        xl = T("time", 22, GREY_A).next_to(ax.c2p(10, 0), DOWN, buff=0.12)
        normal = DashedLine(ax.c2p(0, 4), ax.c2p(9.8, 4), color=GREY_A, stroke_width=2)
        nl = T("normal", 22, GREY_A).next_to(ax.c2p(0, 4), LEFT, buff=0.1)
        self.play(Create(ax), FadeIn(yl), FadeIn(xl), Create(normal), FadeIn(nl), run_time=1)
        pts = [(0.0, 4), (1.0, 4), (1.4, 3.0), (1.8, 4.5), (2.4, 7.2), (3.0, 7.6), (6.0, 7.6), (6.8, 7.0),
               (7.6, 4.0), (8.6, 1.6), (9.6, 1.2)]

        def seg(a, b, color):
            m = VMobject(color=color, stroke_width=5)
            m.set_points_smoothly([ax.c2p(*p) for p in pts[a:b + 1]])
            return m
        stress = Arrow(ax.c2p(1.0, 9.4), ax.c2p(1.0, 5.2), buff=0, color=RED, stroke_width=5)
        st = T("stressor begins", 22, RED).next_to(stress, RIGHT, buff=0.1).shift(UP * 0.3)
        self.play(Create(seg(0, 1, CHALK)), run_time=0.6)
        self.play(GrowArrow(stress), FadeIn(st))
        self.caption("A stressor starts and keeps going.", color=RED, wait=0.6)

        def zone(x0, x1, color, label):
            r = Rectangle(width=ax.c2p(x1, 0)[0] - ax.c2p(x0, 0)[0], height=ax.c2p(0, 9)[1] - ax.c2p(0, 0)[1],
                          stroke_width=0, fill_color=color, fill_opacity=0.12)
            r.move_to([(ax.c2p(x0, 0)[0] + ax.c2p(x1, 0)[0]) / 2, (ax.c2p(0, 0)[1] + ax.c2p(0, 9)[1]) / 2, 0])
            lab = T(label, SMALL, color).next_to(ax.c2p((x0 + x1) / 2, 0), DOWN, buff=0.35)
            return r, lab
        z1, l1 = zone(1.0, 2.6, C3, "1 alarm")
        self.play(FadeIn(z1), FadeIn(l1), Create(seg(1, 4, C3)), run_time=1.4)
        self.caption("Alarm: a brief dip, then fight-or-flight surge.", color=C3, wait=1.0)
        z2, l2 = zone(2.6, 6.6, C2, "2 resistance")
        self.play(FadeIn(z2), FadeIn(l2), Create(seg(4, 7, C2)), run_time=1.6)
        self.caption("Resistance: the body stays mobilized, using reserves.", color=C2, wait=1.0)
        z3, l3 = zone(6.6, 9.8, RED, "3 exhaustion")
        self.play(FadeIn(z3), FadeIn(l3), Create(seg(7, 10, RED)), run_time=1.6)
        ill = T("illness more likely", 22, RED).next_to(ax.c2p(8.8, 1.4), UP, buff=0.2)
        self.play(FadeIn(ill))
        self.caption("Exhaustion: reserves run out, below normal.", color=RED, wait=1.2)
        self.caption("Long stress wears the body down (Selye).", wait=1.2)
        self.ending("Which stage is the person in your example in?")
