import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-feedback-loops",
    "title": "Negative and positive feedback",
    "courses": ["AP Biology"],
    "unit": "Bio 4: Cell Communication and Cell Cycle",
    "ced_topics": ["4.4"],
    "concept": "Negative feedback opposes a change and brings a variable back toward its set point (homeostasis), while positive feedback amplifies a change, pushing the system further from its starting point until some outside event ends the loop",
    "description": "A loop of three boxes (blood glucose rises → pancreas releases insulin → cells take up glucose) has a '−' arrow back to the start, and a graph shows glucose spiking after a meal then settling back to the set point in damped swings. The loop then becomes contractions → oxytocin released → stronger contractions with a '+' arrow, and the graph shows contraction strength climbing faster and faster until birth ends it.",
    "tags": ["negative feedback", "positive feedback", "homeostasis", "set point", "blood glucose insulin", "oxytocin labor contractions", "feedback loop", "response opposes stimulus", "amplifies the change", "regulation"],
    "aliases": ["difference between positive and negative feedback", "is blood sugar regulation negative feedback", "why is childbirth positive feedback"],
    "example": "insulin lowering blood glucose (negative); oxytocin and contractions (positive)",
}


def loop(labels, color, sign):
    g, boxes, arrows = cycle(labels, radius=1.45, color=color, size=24)
    s = T(sign, BIG, HI).move_to(arrows[-1].get_center() + LEFT * 0.35 + UP * 0.1)
    return VGroup(g, s), boxes, arrows, s


class BioFeedbackLoops(BoardScene):
    def construct(self):
        self.title("Negative vs positive feedback")
        ax, ex = board_axes((0, 10, 2), (60, 140, 20), x_len=5.6, y_len=3.6, numbers=False,
                            x_label="time", y_label="", size=22)
        VGroup(ax, ex).move_to([3.4, -0.1, 0])
        gt = T("blood glucose", SMALL, C1).move_to([3.4, 2.35, 0])
        neg, nb, na, ns = loop(["glucose rises", "insulin\nreleased", "cells take\nup glucose"], C1, "−")
        neg.move_to([-3.5, 0.0, 0])
        self.play(LaggedStart(*[FadeIn(b) for b in nb], lag_ratio=0.3), run_time=1.0)
        self.play(LaggedStart(*[GrowArrow(a) for a in na], lag_ratio=0.3), run_time=1.0)
        self.play(Write(ns))
        self.caption("Negative feedback: the response opposes the change.", wait=0.8)

        sp = DashedLine(ax.c2p(0, 90), ax.c2p(10, 90), color=GREY_A, stroke_width=2)
        spl = T("set point", 22, GREY_A).next_to(ax.c2p(0, 90), LEFT, buff=0.1)
        self.play(Create(ax), FadeIn(ex), Write(gt), Create(sp), Write(spl), run_time=1.0)

        def gl(t):
            s = t - 1
            return 90 if s <= 0 else 90 + 45 * np.exp(-0.45 * s) * np.sin(1.3 * s)
        g1 = ax.plot(gl, x_range=[0, 10], color=C1, stroke_width=4)
        meal = T("meal", 22, CHALK).next_to(ax.c2p(1, 90), DOWN, buff=0.15)
        self.play(Create(g1), Write(meal), run_time=2.2, rate_func=linear)
        self.caption("Glucose spikes, then settles back to the set point.", wait=1.0)
        self.caption("That keeps the body near balance: homeostasis.", wait=0.8)

        pos, pb, pa, ps = loop(["contractions", "oxytocin\nreleased", "stronger\ncontractions"], C3, "+")
        pos.move_to([-3.5, 0.0, 0])
        gt2 = T("contraction strength", SMALL, C3).move_to(gt)
        self.play(FadeOut(neg), FadeOut(g1), FadeOut(meal), FadeOut(sp), FadeOut(spl), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(b) for b in pb], lag_ratio=0.3), ReplacementTransform(gt, gt2), run_time=1.0)
        self.play(LaggedStart(*[GrowArrow(a) for a in pa], lag_ratio=0.3), Write(ps), run_time=1.0)
        self.caption("Positive feedback: the response boosts the change.", wait=0.6)
        g2 = ax.plot(lambda t: 65 + 3 * np.exp(0.42 * t), x_range=[0, 7.6], color=C3, stroke_width=4)
        self.play(Create(g2), run_time=2.0, rate_func=linear)
        end = Line(ax.c2p(7.6, 139), ax.c2p(7.9, 66), color=C3, stroke_width=4)
        bl = T("birth", SMALL, HI).next_to(ax.c2p(8.2, 80), RIGHT, buff=0.1)
        self.play(Create(end), Write(bl))
        self.caption("It keeps growing until an outside event ends it.", wait=1.4)
        self.ending("Does the response in your problem oppose or boost?")
