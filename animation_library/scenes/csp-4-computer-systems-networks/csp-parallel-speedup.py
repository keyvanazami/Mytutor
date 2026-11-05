import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csp-parallel-speedup",
    "title": "Sequential vs parallel computing and speedup",
    "courses": ["AP Computer Science Principles"],
    "unit": "CSP 4: Computer Systems and Networks",
    "ced_topics": ["4.3"],
    "concept": "A sequential solution takes the sum of all task times; a parallel solution takes as long as its busiest processor, and speedup = sequential time ÷ parallel time, which is limited by the longest task",
    "description": "Tasks of 50, 30 and 20 seconds run one after another on 1 processor for 100 s; on 2 processors (50 on one, 30 + 20 on the other) a time line sweeps to 50 s for a speedup of 100 ÷ 50 = 2; on 3 processors each gets one task but the 50 s task still sets the time, so the speedup stays 2.",
    "tags": ["parallel computing", "sequential computing", "speedup", "processors", "distributed computing", "time of parallel solution", "longest task", "efficiency", "multiple processors"],
    "aliases": ["how do I calculate speedup", "how long does the parallel solution take", "why doesn't adding processors keep helping"],
    "example": "tasks 50 s, 30 s, 20 s on 1, 2 and 3 processors",
}

S = 0.085
X0 = -4.6


def task(label, secs, color, y, start=0):
    r = Rectangle(width=secs * S, height=0.55, stroke_color=color, stroke_width=3, fill_color=color, fill_opacity=0.45)
    r.move_to([X0 + (start + secs / 2) * S, y, 0])
    return VGroup(r, T(f"{label} {secs}s", 24).move_to(r))


class CspParallelSpeedup(BoardScene):
    def construct(self):
        self.title("Parallel computing and speedup")
        axis = Line([X0, -0.95, 0], [X0 + 100 * S, -0.95, 0], color=GREY_B, stroke_width=2)
        ticks = VGroup(*[T(f"{t}", 20, GREY_A).next_to([X0 + t * S, -0.95, 0], DOWN, buff=0.1) for t in range(0, 101, 25)])
        unit = T("seconds", 20, GREY_A).next_to(axis, RIGHT, buff=0.2)
        self.play(Create(axis), FadeIn(ticks), FadeIn(unit), run_time=0.6)

        lab1 = T("1 CPU", SMALL, GREY_A).move_to([X0 - 1.1, 2.2, 0])
        seq = [task("A", 50, C1, 2.2, 0), task("B", 30, C2, 2.2, 50), task("C", 20, C4, 2.2, 80)]
        self.play(FadeIn(lab1), run_time=0.3)
        for t in seq:
            self.play(GrowFromEdge(t, LEFT), run_time=0.55)
        n1 = T("sequential: 50 + 30 + 20 = 100 s", SMALL, CHALK).move_to([0.2, -1.75, 0])
        self.play(FadeIn(n1), run_time=0.4)
        self.caption("Sequential: one task after another, 100 s.", wait=1.2)

        labs2 = VGroup(T("CPU 1", SMALL, GREY_A).move_to([X0 - 1.1, 1.1, 0]), T("CPU 2", SMALL, GREY_A).move_to([X0 - 1.1, 0.3, 0]))
        par = [task("A", 50, C1, 1.1, 0), task("B", 30, C2, 0.3, 0), task("C", 20, C4, 0.3, 30)]
        self.play(FadeIn(labs2), run_time=0.3)
        sweep = DashedLine([X0, 2.6, 0], [X0, -0.95, 0], color=HI, stroke_width=3)
        self.add(sweep)
        self.play(GrowFromEdge(par[0], LEFT), GrowFromEdge(par[1], LEFT), sweep.animate.shift(RIGHT * 30 * S), run_time=0.9,
                  rate_func=linear)
        self.play(GrowFromEdge(par[2], LEFT), sweep.animate.shift(RIGHT * 20 * S), run_time=0.6, rate_func=linear)
        n2 = T("2 CPUs: 50 s   speedup = 100 ÷ 50 = 2", SMALL, HI).move_to([0.2, -2.35, 0])
        self.play(FadeIn(n2), run_time=0.4)
        self.caption("In parallel the time is the busiest CPU's: 50 s.", wait=1.4)
        self.caption("Speedup = sequential time ÷ parallel time.", wait=1.4)

        labs3 = VGroup(T("CPU 1", SMALL, GREY_A).move_to([X0 - 1.1, 1.1, 0]), T("CPU 2", SMALL, GREY_A).move_to([X0 - 1.1, 0.4, 0]),
                       T("CPU 3", SMALL, GREY_A).move_to([X0 - 1.1, -0.3, 0]))
        par3 = [task("A", 50, C1, 1.1, 0), task("B", 30, C2, 0.4, 0), task("C", 20, C4, -0.3, 0)]
        for t in par3:
            t[0].stretch_to_fit_height(0.5)
            t[1].move_to(t[0])
        self.play(*[Transform(a, b) for a, b in zip(par, par3)], Transform(labs2, labs3[:2]), FadeIn(labs3[2]),
                  run_time=0.9)
        self.play(Transform(n2, T("3 CPUs: still 50 s   speedup still 2", SMALL, C3).move_to(n2)),
                  Indicate(par[0], color=HI), run_time=0.8)
        self.caption("A third CPU doesn't help: the 50 s task sets the time.", wait=1.8)
        self.ending("In your problem, which processor finishes last?")
