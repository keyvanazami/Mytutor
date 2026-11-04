import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chi-square-independence",
    "title": "Chi-square tests for independence and homogeneity: expected counts",
    "courses": ["AP Statistics"],
    "unit": "Stats 8: Inference for categorical data: chi-square",
    "ced_topics": ["8.4", "8.5", "8.6"],
    "concept": "In a two-way table the expected count for a cell is (row total × column total) / grand total; χ² sums (O − E)²/E over all cells with df = (rows − 1)(columns − 1); independence uses one sample, homogeneity compares separate groups",
    "description": "How 9th and 12th graders get to school (bus, car, walk): one expected count is built as 60 × 45 / 120 = 22.5, the full expected table fills in beside the observed one, the biggest mismatches light up, and χ² = 22.2 with df = (2 − 1)(3 − 1) = 2 gives a tiny p-value: grade and travel are associated.",
    "tags": ["chi-square test for independence", "chi-square test for homogeneity", "expected counts", "two-way table", "row total times column total over grand total", "degrees of freedom (r − 1)(c − 1)", "association", "contribution to chi-square"],
    "aliases": ["how to find expected counts", "independence vs homogeneity", "chi-square two-way table"],
    "example": "9th vs 12th grade by bus/car/walk, 120 students",
}


class ChiSquareIndependence(BoardScene):
    def construct(self):
        self.title("Chi-square for two-way tables")
        obs = [[30, 10, 20], [15, 35, 10]]
        rows_t, cols_t, tot = [60, 60], [45, 45, 30], 120
        W, H = 1.25, 0.62
        def table(origin, vals, color, head):
            g = VGroup()
            names = ["", "bus", "car", "walk", "total"]
            for j, n in enumerate(names):
                if n:
                    g.add(T(n, SMALL, HI).move_to(origin + np.array([j * W, 0, 0])))
            for i, rn in enumerate(["9th", "12th"]):
                g.add(T(rn, SMALL, HI).move_to(origin + np.array([0, -(i + 1) * H, 0])))
                for j in range(3):
                    g.add(T(f"{vals[i][j]:g}", SMALL, color).move_to(origin + np.array([(j + 1) * W, -(i + 1) * H, 0])))
                g.add(T(str(rows_t[i]), SMALL, GREY_A).move_to(origin + np.array([4 * W, -(i + 1) * H, 0])))
            for j in range(3):
                g.add(T(str(cols_t[j]), SMALL, GREY_A).move_to(origin + np.array([(j + 1) * W, -3 * H, 0])))
            g.add(T(str(tot), SMALL, GREY_A).move_to(origin + np.array([4 * W, -3 * H, 0])))
            g.add(T(head, MID, color).move_to(origin + np.array([2.5 * W, 0.65, 0])))
            return g
        o = table(np.array([-6.4, 2.0, 0]), obs, C1, "observed")
        self.play(FadeIn(o), run_time=1.2)
        self.caption("H0: grade and how you travel are independent.", wait=1.2)
        exp = [[r * c / tot for c in cols_t] for r in rows_t]
        e = table(np.array([0.6, 2.0, 0]), exp, C2, "expected")
        calc = row(T("E =", SMALL), frac("60 × 45", "120", SMALL), T("= 22.5", SMALL, C2)).move_to([3.5, -1.0, 0])
        self.play(Write(calc), run_time=1.2)
        self.caption("Expected = row total × column total / grand total.", wait=1.4)
        self.play(FadeIn(e), run_time=1.2)
        big = VGroup(*[SurroundingRectangle(o[k], color=C3, buff=0.08) for k in (5, 11)])
        self.play(Create(big))
        self.caption("Biggest gaps: 9th graders by bus, 12th graders by car.", wait=1.4)
        self.play(FadeOut(calc))
        res = side_panel(T("χ² = Σ (O − E)²/E ≈ 22.2", MID, HI), T("df = (2 − 1)(3 − 1) = 2", SMALL), T("p-value < 0.001", MID, C3),
                         center_x=0, width=9, top=-0.4, buff=0.2)
        self.play(Write(res), run_time=2)
        self.caption("Strong evidence grade and travel mode are associated.", color=HI, wait=2)
        self.ending("One sample, two variables: independence. Separate groups: homogeneity.")
