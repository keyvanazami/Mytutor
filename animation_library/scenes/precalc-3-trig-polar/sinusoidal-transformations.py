import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "sinusoidal-transformations",
    "title": "Amplitude, period, phase shift and midline",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 3: Trigonometric and polar functions",
    "ced_topics": ["P 3.6", "P 3.7"],
    "concept": "sinusoidal functions y = a·sin(b(x − c)) + d: |a| is the amplitude, 2π/b the period, c the phase shift and d the midline; modeling periodic data",
    "description": "Starting from y = sin x the wave is stretched to amplitude 2, squeezed to period π (b = 2), shifted right by π/4 and raised to midline 1, with each parameter highlighted as it changes.",
    "tags": ["amplitude", "period", "phase shift", "midline", "vertical shift", "sinusoidal", "transformations of sine", "trig graph", "sinusoidal model"],
    "aliases": ["find the period", "a sin(b(x - c)) + d", "graph a transformed sine"],
    "example": "y = 2 sin(2(x − π/4)) + 1",
}


class SinusoidalTransformations(BoardScene):
    def construct(self):
        self.title("a · sin(b(x − c)) + d")
        ax = Axes(x_range=[0, TAU, PI / 2], y_range=[-2.5, 3.5, 1], x_length=7.6, y_length=4.6,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(LEFT * 2.4 + DOWN * 0.4)
        ticks = VGroup(*[T(s, SMALL, GREY_A).next_to(ax.c2p(v, 0), DOWN, buff=0.12) for v, s in ((PI / 2, "π/2"), (PI, "π"), (3 * PI / 2, "3π/2"), (TAU, "2π"))])
        self.play(Create(ax), FadeIn(ticks))
        a, b, c, d = (ValueTracker(v) for v in (1, 1, 0, 0))
        wave = always_redraw(lambda: ax.plot(lambda x: a.get_value() * np.sin(b.get_value() * (x - c.get_value())) + d.get_value(),
                                             x_range=[0, TAU], color=C1, stroke_width=4))
        mid = always_redraw(lambda: DashedLine(ax.c2p(0, d.get_value()), ax.c2p(TAU, d.get_value()), color=GREY_B, stroke_width=2))
        read = always_redraw(lambda: side_panel(
            T(f"a = {a.get_value():.1f}  amplitude", MID, C3),
            T(f"b = {b.get_value():.1f}  period 2π/b", MID, C2),
            T(f"c = {c.get_value() / PI:.2f}π  shift right", MID, C4),
            T(f"d = {d.get_value():.1f}  midline", MID, HI), center_x=4.3, width=4.6))
        self.add(mid, wave, read)
        self.caption("Start with y = sin x.", wait=1)
        self.play(a.animate.set_value(2), run_time=1.5)
        self.caption("a = 2: twice as tall (amplitude 2).", wait=1)
        self.play(b.animate.set_value(2), run_time=1.5)
        self.caption("b = 2: two waves per 2π, so period π.", wait=1)
        self.play(c.animate.set_value(PI / 4), run_time=1.5)
        self.caption("c = π/4: slide right by π/4.", wait=1)
        self.play(d.animate.set_value(1), run_time=1.5)
        self.caption("d = 1: the midline moves up to y = 1.", wait=1)
        self.caption("Read each number off the graph: height, length, start, middle.", color=HI, wait=2.5)
        self.ending("Which of a, b, c, d can you read from yours?")
