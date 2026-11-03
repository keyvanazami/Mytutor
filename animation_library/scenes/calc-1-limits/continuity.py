import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "continuity",
    "title": "Continuity and the three kinds of break",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 1: Limits and continuity",
    "ced_topics": ["1.10", "1.11", "1.12", "1.13"],
    "concept": "continuity at a point: f(a) is defined, the limit exists, and they are equal; removable, jump and infinite discontinuities",
    "description": "Three small graphs show a hole (removable), a jump, and a vertical asymptote (infinite), then a checklist of the three conditions for continuity.",
    "tags": ["continuity", "continuous", "discontinuity", "removable discontinuity", "jump discontinuity", "infinite discontinuity", "vertical asymptote", "piecewise"],
    "aliases": ["is the function continuous", "types of discontinuities", "three conditions of continuity"],
    "example": "generic hole, jump and asymptote sketches",
}


class Continuity(BoardScene):
    def construct(self):
        self.title("Continuous = draw it without lifting the chalk")
        panels = VGroup()
        names = ["hole (removable)", "jump", "asymptote (infinite)"]
        for i in range(3):
            ax = Axes(x_range=[-2, 2, 1], y_range=[-2, 3, 1], x_length=3.6, y_length=3,
                      axis_config={"color": GREY_B, "include_tip": False, "include_numbers": False})
            if i == 0:
                c = ax.plot(lambda x: 0.5 * x + 1, x_range=[-2, 2], color=C1)
                mark = Circle(radius=0.08, color=C1).set_fill(BOARD, 1).move_to(ax.c2p(0.5, 1.25))
                art = VGroup(c, mark)
            elif i == 1:
                art = VGroup(ax.plot(lambda x: 0.4 * x, x_range=[-2, 0.5], color=C1),
                             ax.plot(lambda x: 0.4 * x + 1.5, x_range=[0.5, 2], color=C1))
            else:
                art = VGroup(ax.plot(lambda x: 0.4 / (x - 0.5), x_range=[-2, 0.37], color=C1),
                             ax.plot(lambda x: 0.4 / (x - 0.5), x_range=[0.65, 2], color=C1),
                             DashedLine(ax.c2p(0.5, -2), ax.c2p(0.5, 3), color=C3))
            lab = T(names[i], SMALL, C3).next_to(ax, DOWN, buff=0.2)
            panels.add(VGroup(ax, art, lab))
        panels.arrange(RIGHT, buff=0.5).shift(UP * 0.1)
        for p in panels:
            self.play(Create(p[0]), Create(p[1]), FadeIn(p[2]), run_time=1.2)
            self.wait(0.6)
        self.caption("Each one breaks a rule. Here are the rules:", wait=1)
        self.play(FadeOut(panels))
        rules = VGroup(
            T("1.  f(a) is defined", MID),
            T("2.  lim f(x) as x → a exists", MID),
            T("3.  the limit equals f(a)", MID),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.45).move_to(UP * 0.4)
        for r in rules:
            self.play(Write(r), run_time=1)
            self.wait(0.8)
        self.play(rules.animate.set_color(HI))
        self.caption("All three must hold for f to be continuous at a.", color=HI, wait=2.5)
        self.ending("Which rule fails at your point?")
