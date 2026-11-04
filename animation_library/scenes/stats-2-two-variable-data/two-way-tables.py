import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "two-way-tables",
    "title": "Two-way tables: marginal and conditional relative frequencies",
    "courses": ["AP Statistics"],
    "unit": "Stats 2: Exploring two-variable data",
    "ced_topics": ["2.2", "2.3"],
    "concept": "In a two-way table, marginal relative frequencies use the row or column totals over the grand total; conditional relative frequencies divide by the total of just one row or column and are compared to look for association",
    "description": "A table of 9th and 12th graders by whether they own a car: the totals light up for marginal frequencies (60/200), then each grade's own column becomes the denominator (10/100 vs 50/100), and a segmented bar chart shows the difference as an association.",
    "tags": ["two-way table", "contingency table", "marginal relative frequency", "conditional relative frequency", "joint relative frequency", "segmented bar graph", "association between categorical variables", "mosaic plot"],
    "aliases": ["conditional proportion from a table", "row and column totals", "is there an association"],
    "example": "grade (9th, 12th) by owns a car: 10/100 vs 50/100",
}


class TwoWayTables(BoardScene):
    def construct(self):
        self.title("Two-way tables")
        cells = [["", "9th", "12th", "Total"],
                 ["Car", "10", "50", "60"],
                 ["No car", "90", "50", "140"],
                 ["Total", "100", "100", "200"]]
        W, H = 1.55, 0.7
        grid = VGroup()
        texts = {}
        for i, r in enumerate(cells):
            for j, c in enumerate(r):
                box = Rectangle(width=W, height=H, stroke_color=GREY_B, stroke_width=2)
                box.move_to([-5.3 + j * W, 1.6 - i * H, 0])
                grid.add(box)
                if c:
                    col = HI if (i == 0 or j == 0) else CHALK
                    t = T(c, SMALL, col).move_to(box)
                    texts[(i, j)] = t
                    grid.add(t)
        self.play(FadeIn(grid), run_time=1.2)
        self.caption("200 students, by grade and car ownership.", wait=1)

        def hl(keys, color):
            return VGroup(*[SurroundingRectangle(texts[k], color=color, buff=0.12) for k in keys])

        h1 = hl([(1, 3), (3, 3)], C2)
        m = side_panel(T("Marginal: 60/200 = 30% own a car", MID, C2), center_x=3.6, width=6.2)
        self.play(Create(h1), Write(m))
        self.caption("Marginal: a total over the grand total.", wait=1.3)

        h2 = hl([(1, 1), (3, 1)], C1)
        h3 = hl([(1, 2), (3, 2)], C3)
        c1 = T("Given 9th: 10/100 = 10%", MID, C1)
        c2 = T("Given 12th: 50/100 = 50%", MID, C3)
        m2 = side_panel(m[0].copy(), c1, c2, center_x=3.6, width=6.2)
        self.play(ReplacementTransform(h1, h2), ReplacementTransform(m, VGroup(m2[0])), Write(c1))
        self.play(ReplacementTransform(h2, h3), Write(c2))
        self.caption("Conditional: divide by just that group's total.", wait=1.3)
        self.play(FadeOut(h3))

        base_y, hgt = -2.6, 2.4
        bars = VGroup()
        for k, (x, frac_car, col) in enumerate(((0.9, 0.1, C1), (2.7, 0.5, C3))):
            car = Rectangle(width=1.2, height=hgt * frac_car, fill_color=col, fill_opacity=0.8, stroke_color=BOARD)
            no = Rectangle(width=1.2, height=hgt * (1 - frac_car), fill_color=GREY_D, fill_opacity=0.8, stroke_color=BOARD)
            no.move_to([x, base_y + no.height / 2, 0])
            car.next_to(no, UP, buff=0)
            lab = T(["9th", "12th"][k], SMALL).next_to(no, DOWN, buff=0.1)
            bars.add(VGroup(no, car, lab))
        key = T("colour = owns a car", SMALL).move_to([5.3, -1.0, 0])
        self.play(*[GrowFromEdge(b, DOWN) for b in bars], FadeIn(key), run_time=1.2)
        self.caption("10% vs 50%: grade and car ownership are associated.", color=HI, wait=2)
        self.ending("Compare conditional percents, not raw counts.")
