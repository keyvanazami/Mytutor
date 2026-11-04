import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bias-in-sampling",
    "title": "Bias and variability in sampling",
    "courses": ["AP Statistics"],
    "unit": "Stats 3: Collecting data",
    "ced_topics": ["3.4", "5.4"],
    "concept": "Bias is a method that misses the truth in the same direction every time (voluntary response, undercoverage, nonresponse, response bias); variability is scatter from sample to sample, reduced by larger samples but bias is not",
    "description": "Four targets with repeated sample estimates as shots: unbiased with high variability, biased with low variability, both, and the goal; then the four common sources of sampling bias are listed with one-line examples.",
    "tags": ["bias", "sampling bias", "voluntary response bias", "undercoverage", "nonresponse bias", "response bias", "wording of questions", "variability", "unbiased estimator", "bias vs variability"],
    "aliases": ["types of bias", "does a bigger sample fix bias", "what is undercoverage"],
    "example": "target diagrams and an online poll",
}


class BiasInSampling(BoardScene):
    def construct(self):
        self.title("Bias and variability")
        rng = np.random.default_rng(11)
        cases = [("unbiased,\nhigh variability", (0, 0), 0.55, C1), ("biased,\nlow variability", (0.55, 0.45), 0.12, C3),
                 ("biased,\nhigh variability", (0.5, -0.4), 0.45, C4), ("unbiased,\nlow variability", (0, 0), 0.12, C2)]
        targets = VGroup()
        for k, (name, off, spread, col) in enumerate(cases):
            c = np.array([-5.1 + k * 3.4, 0.8, 0])
            rings = VGroup(*[Circle(r, color=GREY_B, stroke_width=2).move_to(c) for r in (1.2, 0.8, 0.4)])
            bull = Dot(c, radius=0.07, color=HI)
            shots = VGroup(*[Dot(c + np.array([off[0] + rng.normal(0, spread), off[1] + rng.normal(0, spread), 0]), radius=0.06, color=col)
                             for _ in range(10)])
            lab = T(name, SMALL, col).next_to(rings, DOWN, buff=0.2)
            targets.add(VGroup(rings, bull, shots, lab))
        self.caption("Each shot is one sample's estimate; the bullseye is the truth.", wait=0)
        for t in targets:
            self.play(Create(t[0]), FadeIn(t[1]), run_time=0.4)
            self.play(LaggedStart(*[FadeIn(s, scale=2) for s in t[2]], lag_ratio=0.08), Write(t[3]), run_time=1)
        self.caption("Bias: off in the same direction. Bigger samples don't fix it.", wait=2)
        self.clear_board()
        srcs = side_panel(
            row(T("Voluntary response:", SMALL, C3), T("people choose to answer an online poll", SMALL)),
            row(T("Undercoverage:", SMALL, C3), T("some groups can't be picked (no phone)", SMALL)),
            row(T("Nonresponse:", SMALL, C3), T("picked people don't reply", SMALL)),
            row(T("Response bias:", SMALL, C3), T("wording or lying changes the answers", SMALL)),
            center_x=0, width=12, top=2.4, buff=0.5)
        for r in srcs:
            self.play(Write(r), run_time=0.9)
            self.wait(0.6)
        self.caption("Name the bias and say which way it pushes the estimate.", color=HI, wait=2)
        self.ending("Ask: who was left out, or who chose themselves?")
