import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "related-rates",
    "title": "Related rates: the sliding ladder",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 4: Contextual applications of differentiation",
    "ced_topics": ["4.4", "4.5"],
    "concept": "related rates: write an equation linking the quantities, differentiate it with respect to time, then plug in the known rates and values",
    "description": "A 10 ft ladder slides away from a wall; x² + y² = 100 is differentiated to 2x·dx/dt + 2y·dy/dt = 0, showing the top falls faster as the bottom moves out at a steady rate.",
    "tags": ["related rates", "ladder problem", "dx/dt", "dy/dt", "differentiate with respect to time", "pythagorean theorem", "rates of change", "word problem"],
    "aliases": ["how fast is the top sliding down", "rates with respect to time", "related rates steps"],
    "example": "10 ft ladder, bottom moving at 1 ft/s",
}


class RelatedRates(BoardScene):
    def construct(self):
        self.title("Related rates")
        origin = LEFT * 5.2 + DOWN * 2.4
        s = 0.42
        wall = Line(origin, origin + UP * 4.6, color=GREY_B, stroke_width=6)
        floor = Line(origin, origin + RIGHT * 5.2, color=GREY_B, stroke_width=6)
        x = ValueTracker(3.0)
        y = lambda: np.sqrt(100 - x.get_value() ** 2)
        ladder = always_redraw(lambda: Line(origin + RIGHT * x.get_value() * s, origin + UP * y() * s, color=C3, stroke_width=7))
        xl = always_redraw(lambda: T(f"x = {x.get_value():.1f}", SMALL, C1).next_to(origin + RIGHT * x.get_value() * s / 2, DOWN, buff=0.15))
        yl = always_redraw(lambda: T(f"y = {y():.1f}", SMALL, C2).next_to(origin + UP * y() * s / 2, LEFT, buff=0.1))
        self.play(Create(wall), Create(floor), Create(ladder), FadeIn(xl), FadeIn(yl))
        steps = side_panel(
            T("1. Link them:  x² + y² = 100", MID),
            T("2. d/dt:  2x·dx/dt + 2y·dy/dt = 0", MID),
            T("3. Plug in, solve for dy/dt", MID),
            center_x=3.1, top=2.5,
        )
        self.play(Write(steps[0]))
        self.caption("The bottom slides out at a steady 1 ft/s…", wait=0.2)
        self.play(x.animate.set_value(6), run_time=3, rate_func=linear)
        self.play(Write(steps[1]))
        self.caption("Differentiate with respect to time t: every variable gets a rate.")
        self.play(Write(steps[2]))
        rate = always_redraw(lambda: T(f"dy/dt = −x/y · 1 = {-x.get_value() / y():.2f} ft/s", MID, HI)
                             .next_to(steps, DOWN, buff=0.5, aligned_edge=LEFT))
        self.add(rate)
        self.caption("…but the top falls faster and faster.", wait=0.2)
        self.play(x.animate.set_value(9.3), run_time=3.5, rate_func=linear)
        self.caption("Plug numbers in only AFTER you differentiate.", color=HI, wait=2.5)
        self.ending("What equation links the quantities in your problem?")
