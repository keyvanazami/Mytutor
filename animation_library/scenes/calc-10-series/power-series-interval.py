import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "power-series-interval",
    "title": "Radius and interval of convergence",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 10: Infinite sequences and series",
    "ced_topics": ["10.13", "10.14", "10.15"],
    "concept": "a power series converges on an interval centred at a with radius R found by the ratio test; the endpoints must be checked separately",
    "description": "For Σ (x − 1)ⁿ / (n·2ⁿ), the ratio test gives |x − 1|/2 < 1, so the radius is 2 around x = 1; the endpoints −1 (alternating harmonic, converges) and 3 (harmonic, diverges) are tested one by one, giving [−1, 3).",
    "tags": ["power series", "interval of convergence", "radius of convergence", "ratio test", "endpoints", "center", "converge"],
    "aliases": ["find the interval of convergence", "check the endpoints", "where does the power series converge"],
    "example": "Σ (x − 1)ⁿ / (n · 2ⁿ), interval [−1, 3)",
}


class PowerSeriesInterval(BoardScene):
    def construct(self):
        self.title("Interval of convergence")
        s = T("Σ (x − 1)ⁿ / (n · 2ⁿ)", BIG).shift(UP * 2)
        self.play(Write(s))
        steps = VGroup(T("ratio test:  |x − 1| / 2 < 1", MID), T("|x − 1| < 2  →  radius R = 2, centre 1", MID, C2)).arrange(DOWN, buff=0.3).next_to(s, DOWN, buff=0.4)
        self.play(Write(steps[0]))
        self.caption("The ratio test gives the radius.")
        self.play(Write(steps[1]))
        line = NumberLine(x_range=[-3, 5, 1], length=10, color=GREY_B, include_numbers=False).shift(DOWN * 1.3)
        nl = VGroup(*[T(str(k), SMALL, GREY_A).next_to(line.n2p(k), DOWN, buff=0.15) for k in range(-3, 6)])
        self.play(Create(line), FadeIn(nl))
        band = Line(line.n2p(-1), line.n2p(3), color=C2, stroke_width=10)
        self.play(Create(band))
        self.caption("Inside the band it converges; outside it diverges.")
        left = Dot(line.n2p(-1), color=C2, radius=0.13)
        right = open_dot(line.n2p(3), C3, 0.13)
        ll = T("x = −1: Σ (−1)ⁿ/n converges", SMALL, C2).next_to(line.n2p(-1), UP, buff=0.4)
        rl = T("x = 3: Σ 1/n diverges", SMALL, C3).next_to(line.n2p(3), UP, buff=0.4)
        self.play(FadeIn(left), Write(ll))
        self.play(FadeIn(right), Write(rl))
        self.caption("Endpoints need their own test: here [−1, 3).", color=HI, wait=2.5)
        self.ending("What happens at each endpoint of yours?")
