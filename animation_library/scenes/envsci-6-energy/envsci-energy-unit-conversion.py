import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-energy-unit-conversion",
    "title": "Energy math: watts to kilowatt-hours to dollars",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 6: Energy Resources and Consumption",
    "ced_topics": ["6.13", "6.2"],
    "concept": "Energy used = power × time; chain conversion factors so the units cancel (W → kWh → dollars), which shows how much an efficient device saves",
    "description": "A 60 W incandescent bulb runs 5 hours a day for 365 days: the factors 60 W × 5 h/day × 365 days are written as a chain, matching units are struck out, and the result is 109,500 Wh = 109.5 kWh, which costs 109.5 × 0.12 = 13.14 dollars a year. A bar for a 9 W LED (16.4 kWh, about 1.97 dollars) grows beside it to show the saving.",
    "tags": ["dimensional analysis", "unit conversion", "kilowatt-hour", "watts and power", "energy cost", "energy conservation", "LED vs incandescent", "APES math", "factor label method", "electricity bill"],
    "aliases": ["how do I convert watts to kilowatt hours", "how to calculate the cost of electricity", "how to do dimensional analysis in APES"],
    "example": "60 W × 5 h/day × 365 days = 109.5 kWh; at 0.12 dollars per kWh = 13.14 dollars; LED 9 W = 16.4 kWh",
}


class EnvsciEnergyUnitConversion(BoardScene):
    def construct(self):
        self.title("Energy math: units cancel")
        prob = T("60 W bulb, 5 hours a day, for 1 year", MID, CHALK).move_to([0, 2.35, 0])
        self.play(FadeIn(prob), run_time=0.6)
        f1 = T("60 W", MID, C1)
        f2 = frac("5 h", "1 day", MID, C1)
        f3 = frac("365 days", "1 yr", MID, C1)
        f4 = frac("1 kW", "1000 W", MID, C2)
        chain = row(f1, T("×"), f2, T("×"), f3, T("×"), f4, buff=0.25).move_to([0, 1.0, 0])
        fit_width(chain, 12.5)
        self.play(FadeIn(chain[0]), run_time=0.4)
        for i in (2, 4):
            self.play(FadeIn(chain[i - 1]), FadeIn(chain[i], shift=LEFT * 0.2), run_time=0.6)
        self.caption("Energy = power × time. Write each factor as a fraction.", wait=0.3)
        self.play(FadeIn(chain[5]), FadeIn(chain[6], shift=LEFT * 0.2), run_time=0.6)

        def strike(m):
            return Line(m.get_corner(DL) + LEFT * 0.05, m.get_corner(UR) + RIGHT * 0.05, color=RED_C, stroke_width=4)
        day_pair = VGroup(strike(f2[2]), strike(f3[0]))
        w_pair = VGroup(strike(f1), strike(f4[2]))
        self.play(Create(day_pair), run_time=0.6)
        self.play(Create(w_pair), run_time=0.6)
        self.caption("Matching units on top and bottom cancel.", color=RED_C, wait=0.3)
        res = row(T("= 109.5 kWh per year", MID, HI)).move_to([0, -0.4, 0])
        self.play(Write(res), run_time=0.8)
        cost = row(T("109.5 kWh ×", MID), frac("0.12 dollars", "1 kWh", SMALL, C2), T("= 13.14 dollars", MID, HI)).move_to([0, -1.5, 0])
        self.play(FadeIn(cost), run_time=0.8)
        self.caption("Then multiply by the price per kWh.", color=C2, wait=0.6)

        self.play(FadeOut(chain), FadeOut(day_pair), FadeOut(w_pair), FadeOut(cost), res.animate.move_to([2.6, 1.0, 0]).scale(0.8), run_time=0.8)
        base = -1.9
        b1 = Rectangle(width=1.4, height=3.0, stroke_width=0, fill_color=C3, fill_opacity=0.8)
        b1.move_to([-2.6, base + 1.5, 0])
        b2 = Rectangle(width=1.4, height=3.0 * 16.4 / 109.5, stroke_width=0, fill_color=C2, fill_opacity=0.8)
        b2.move_to([2.6, base + b2.height / 2, 0])
        l1 = T("60 W bulb: 13.14 dollars", SMALL, C3).next_to(b1, DOWN, buff=0.12)
        l2 = T("9 W LED: 1.97 dollars", SMALL, C2).next_to(b2, DOWN, buff=0.12)
        v2 = T("16.4 kWh", SMALL, C2).next_to(b2, UP, buff=0.1)
        self.play(GrowFromEdge(b1, DOWN), FadeIn(l1), run_time=0.8)
        self.play(GrowFromEdge(b2, DOWN), FadeIn(l2), FadeIn(v2), run_time=0.8)
        self.caption("Same light from an LED uses about 85% less.", color=C2, wait=1.4)
        self.ending("Which units must cancel to reach your answer's units?")
