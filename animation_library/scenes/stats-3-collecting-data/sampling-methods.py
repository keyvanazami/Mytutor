import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "sampling-methods",
    "title": "Sampling methods: SRS, stratified, cluster, systematic",
    "courses": ["AP Statistics"],
    "unit": "Stats 3: Collecting data",
    "ced_topics": ["3.3"],
    "concept": "A simple random sample gives every group of n the same chance; stratified samples randomly within similar groups (strata), cluster samples take whole groups at random, systematic takes every kth after a random start",
    "description": "A school of 100 students drawn as 5 rows (grades) of 20 dots split into 10 homerooms: a sample of 10 is picked four ways (SRS, two from each row, one whole homeroom, every 10th) and the difference is shown.",
    "tags": ["simple random sample", "SRS", "stratified random sample", "strata", "cluster sample", "systematic random sample", "random sampling", "sampling methods", "convenience sample"],
    "aliases": ["stratified vs cluster", "how to take a random sample", "types of sampling"],
    "example": "100 students in 5 rows of 20, samples of 10",
}


class SamplingMethods(BoardScene):
    def construct(self):
        self.title("Sampling methods")
        grid = VGroup()
        for r in range(5):
            for c in range(20):
                grid.add(Dot([-6.3 + c * 0.32, 2.0 - r * 0.62, 0], radius=0.09, color=GREY_B))
        self.play(LaggedStart(*[FadeIn(d) for d in grid], lag_ratio=0.005), run_time=1)
        self.caption("A population of 100 students. Pick 10.", wait=1)
        rng = np.random.default_rng(3)

        def show(idx, name, how, col):
            nonlocal_marks = VGroup(*[grid[i].copy().set_color(col).scale(1.6) for i in idx])
            panel = side_panel(T(name, BIG, col), T(how, SMALL), center_x=3.6, width=5.6)
            return nonlocal_marks, panel

        picks = [
            (list(rng.choice(100, 10, replace=False)), "SRS", "any 10, all equally likely", C1),
            ([r * 20 + int(c) for r in range(5) for c in rng.choice(20, 2, replace=False)], "Stratified", "random 2 from each row (grade)", C2),
            ([r * 20 + c for r in range(5) for c in (12, 13)], "Cluster", "1 whole homeroom picked at random", C3),
            ([s for s in range(4, 100, 10)], "Systematic", "random start, then every 10th", C4),
        ]
        rows = VGroup(*[SurroundingRectangle(VGroup(*grid[r * 20:(r + 1) * 20]), color=C2, buff=0.08, stroke_width=1.5) for r in range(5)])
        rooms = VGroup(*[SurroundingRectangle(VGroup(*[grid[r * 20 + c] for r in range(5) for c in (2 * k, 2 * k + 1)]), color=C3, buff=0.06, stroke_width=1.5)
                         for k in range(10)])
        marks = panel = None
        for idx, name, how, col in picks:
            m, p = show(idx, name, how, col)
            extra = []
            if name == "Stratified":
                extra = [Create(rows)]
            if marks is None:
                self.play(FadeIn(m, scale=1.5), Write(p))
            else:
                self.play(FadeOut(marks), ReplacementTransform(panel, p), FadeIn(m, scale=1.5), *extra)
            if name == "Cluster":
                self.play(FadeOut(rows), Create(rooms), run_time=0.6)
            if name == "Systematic":
                self.play(FadeOut(rooms), run_time=0.3)
            marks, panel = m, p
            self.caption({"SRS": "Every group of 10 has the same chance.",
                          "Stratified": "Strata are alike inside: every grade is represented.",
                          "Cluster": "Clusters (homerooms) are handy groups: take whole ones.",
                          "Systematic": "Quick, but watch for patterns in the list."}[name], wait=1.6)
        self.caption("All four use chance. A convenience sample does not.", color=HI, wait=2)
        self.ending("Name the method and say where the randomness is.")
