import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-ld50-dose-response",
    "title": "Dose-response curves and LD50",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 8: Aquatic and Terrestrial Pollution",
    "ced_topics": ["8.12", "8.13"],
    "concept": "A dose-response curve plots the percent of a test population affected against the dose; the LD50 is the dose that kills 50%, and a lower LD50 means a more toxic substance; the threshold is the highest dose with no observed effect",
    "description": "S-shaped curves of percent mortality against dose (mg per kg body mass, log scale 1 to 1000). A dot climbs the first curve and a dashed line at 50% drops down to its LD50 of 10 mg/kg; a second chemical's curve sits to the right with LD50 = 100 mg/kg, so the first is 10 times more toxic. The flat start of a curve is marked as the threshold.",
    "tags": ["LD50", "lethal dose 50%", "dose-response curve", "toxicity", "threshold dose", "mg per kg", "more toxic", "toxicology", "acute toxicity", "ED50"],
    "aliases": ["what does LD50 mean", "how to read a dose response curve", "which chemical is more toxic"],
    "example": "chemical A LD50 = 10 mg/kg, chemical B LD50 = 100 mg/kg",
}


class EnvsciLd50DoseResponse(BoardScene):
    def construct(self):
        self.title("Dose-response and LD50")
        ax = Axes(x_range=[0, 3, 1], y_range=[0, 100, 25], x_length=7.0, y_length=4.2,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.18,
                               "include_numbers": False}).move_to([-2.2, -0.1, 0])
        xs = VGroup(*[T(s, 20, GREY_A).next_to(ax.c2p(k, 0), DOWN, buff=0.12) for k, s in enumerate(["1", "10", "100", "1000"])])
        ys = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(0, v), LEFT, buff=0.1) for v in (25, 50, 75, 100)])
        xl = T("dose (mg/kg, log scale)", 22, GREY_A).next_to(xs, DOWN, buff=0.12)
        yl = T("% of test animals killed", 22, GREY_A).next_to(ax.c2p(0, 100), UP, buff=0.15).shift(RIGHT * 1.3)
        self.play(Create(ax), FadeIn(xs), FadeIn(ys), FadeIn(xl), FadeIn(yl), run_time=1)
        sig = lambda x, c: 100 / (1 + np.exp(-(x - c) / 0.17))
        ca = ax.plot(lambda x: sig(x, 1.0), x_range=[0, 3], color=C3, stroke_width=5)
        dot = Dot(ax.c2p(0, sig(0, 1)), color=C3, radius=0.1)
        self.add(dot)
        self.play(Create(ca), MoveAlongPath(dot, ca), run_time=2, rate_func=linear)
        self.remove(dot)
        la = T("chemical A", SMALL, C3).next_to(ax.c2p(1.3, 95), LEFT, buff=0.3)
        self.play(FadeIn(la), run_time=0.3)
        self.caption("Bigger dose → more of the test group dies.", color=C3, wait=0.3)
        thr = Brace(Line(ax.c2p(0, 0), ax.c2p(0.55, 0)), UP, color=GREY_A).shift(UP * 0.15)
        tl = T("threshold", 22, GREY_A).next_to(thr, UP, buff=0.08)
        self.play(FadeIn(thr), FadeIn(tl), run_time=0.5)
        self.caption("Below the threshold: no observed effect.", wait=0.3)
        h = DashedLine(ax.c2p(0, 50), ax.c2p(1, 50), color=HI, stroke_width=3)
        v = DashedLine(ax.c2p(1, 50), ax.c2p(1, 0), color=HI, stroke_width=3)
        self.play(Create(h), run_time=0.6)
        self.play(Create(v), run_time=0.6)
        panel = side_panel(T("LD50 = dose that", SMALL, HI), T("kills 50%", SMALL, HI),
                           T("A: LD50 = 10 mg/kg", SMALL, C3), center_x=4.75, width=3.6, top=2.2, buff=0.25)
        self.play(FadeIn(panel), run_time=0.6)
        self.caption("Read across at 50%, then down: LD50 = 10 mg/kg.", color=HI, wait=0.4)
        cb = ax.plot(lambda x: sig(x, 2.0), x_range=[0, 3], color=C1, stroke_width=5)
        lb = T("chemical B", SMALL, C1).next_to(ax.c2p(2.0, 25), RIGHT, buff=0.3)
        h2 = DashedLine(ax.c2p(1, 50), ax.c2p(2, 50), color=C1, stroke_width=3)
        v2 = DashedLine(ax.c2p(2, 50), ax.c2p(2, 0), color=C1, stroke_width=3)
        pb = T("B: LD50 = 100 mg/kg", SMALL, C1).next_to(panel, DOWN, buff=0.25).align_to(panel, LEFT)
        self.play(Create(cb), FadeIn(lb), run_time=1.2)
        self.play(Create(h2), Create(v2), FadeIn(pb), run_time=0.8)
        conc = T("lower LD50 = more toxic", 24, CHALK).next_to(pb, DOWN, buff=0.35).align_to(panel, LEFT)
        self.play(FadeIn(conc), run_time=0.5)
        self.caption("A kills at a tenth the dose: A is 10× more toxic.", color=C3, wait=1.4)
        self.ending("Which curve reaches 50% at the lower dose?")
