import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "psych-reinforcement-schedules",
    "title": "Schedules of reinforcement: ratio vs interval, fixed vs variable",
    "courses": ["AP Psychology"],
    "unit": "Psych 3: Development and Learning",
    "ced_topics": ["3.8"],
    "concept": "Partial reinforcement schedules give reinforcement after a number of responses (ratio) or after time passes (interval), on a fixed or variable basis; ratio schedules produce faster responding, variable schedules produce steady responding that resists extinction, and fixed schedules produce pauses after each reinforcer",
    "description": "A cumulative-response graph builds four lines one by one with tick marks at each reinforcer: variable ratio climbs steepest and steadiest (slot machine), fixed ratio climbs fast with short pauses after each reinforcer (paid per 10 items), variable interval rises at a slow steady rate (pop quizzes / checking email), and fixed interval forms scallops that speed up just before each reinforcer (weekly paycheck, studying before a scheduled test).",
    "tags": ["schedules of reinforcement", "fixed ratio", "variable ratio", "fixed interval", "variable interval", "partial reinforcement", "continuous reinforcement", "operant conditioning", "cumulative record", "resistance to extinction"],
    "aliases": ["which schedule of reinforcement is a slot machine", "difference between ratio and interval schedules", "fixed interval scallop"],
    "example": "VR: slot machine; FR: paid per 10 items; VI: pop quiz; FI: weekly paycheck",
}


class PsychReinforcementSchedules(BoardScene):
    def construct(self):
        self.title("Schedules of reinforcement")
        ax = Axes(x_range=[0, 10, 1], y_range=[0, 10, 1], x_length=7.2, y_length=4.9,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.16,
                               "include_ticks": False})
        ax.move_to([-2.7, -0.15, 0])
        yl = T("total responses", 22, GREY_A).next_to(ax.c2p(0, 10), RIGHT, buff=0.15)
        xl = T("time", 22, GREY_A).next_to(ax.c2p(10, 0), DOWN, buff=0.12)
        self.play(Create(ax), FadeIn(yl), FadeIn(xl), run_time=0.8)

        def curve(pts, color):
            m = VMobject(color=color, stroke_width=5).set_points_as_corners([ax.c2p(*p) for p in pts])
            return m

        def ticks(pts, color):
            return VGroup(*[Line(ax.c2p(*p) + UL * 0.12, ax.c2p(*p) + DR * 0.12, color=color, stroke_width=3)
                            for p in pts])
        # variable ratio: steep, steady
        vr = [(0, 0), (6.6, 9.6)]
        vr_t = [(x, x * 9.6 / 6.6) for x in (0.6, 1.1, 2.3, 2.7, 3.9, 5.2, 5.6)]
        # fixed ratio: steep runs with pauses
        fr, y, x = [(0, 0)], 0.0, 0.0
        fr_t = []
        for _ in range(5):
            x += 1.05; y += 1.6; fr.append((x, y)); fr_t.append((x, y))
            x += 0.4; fr.append((x, y))
        # variable interval: slow steady
        vi = [(0, 0), (10, 4.2)]
        vi_t = [(x, x * 0.42) for x in (1.2, 2.0, 4.1, 5.0, 7.3, 8.6)]
        # fixed interval scallops
        fi_pts, fi_t = [], []
        for k in range(4):
            for s in np.linspace(0, 1, 12):
                fi_pts.append((k * 2.5 + 2.5 * s, k * 0.75 + 0.75 * s ** 3))
            fi_t.append((k * 2.5 + 2.5, k * 0.75 + 0.75))
        fi = VMobject(color=C4, stroke_width=5).set_points_smoothly([ax.c2p(*p) for p in fi_pts])
        items = [
            (curve(vr, HI), ticks(vr_t, HI), "variable ratio", "slot machine", HI, "VR: steepest and steady."),
            (curve(fr, C3), ticks(fr_t, C3), "fixed ratio", "paid per 10 items", C3, "FR: fast, with a pause after each reward."),
            (curve(vi, C1), ticks(vi_t, C1), "variable interval", "pop quizzes", C1, "VI: slow but steady checking."),
            (fi, ticks(fi_t, C4), "fixed interval", "weekly paycheck", C4, "FI: scallops, a burst just before the reward."),
        ]
        rows = VGroup()
        for _, _, name, ex, col, _ in items:
            rows.add(VGroup(T(name, SMALL, col), T(ex, 22, GREY_A)).arrange(DOWN, aligned_edge=LEFT, buff=0.08))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.32).move_to([4.6, 0.3, 0])
        tick_note = VGroup(Line(UL * 0.12, DR * 0.12, color=GREY_A, stroke_width=3), T("= reinforcer", 22, GREY_A)).arrange(RIGHT, buff=0.15)
        tick_note.next_to(rows, DOWN, buff=0.35).align_to(rows, LEFT)
        self.play(FadeIn(tick_note))
        for c, t, _, _, _, cap in [it for it in items]:
            idx = [it[0] for it in items].index(c)
            self.play(Create(c), FadeIn(rows[idx]), run_time=1.4, rate_func=linear)
            self.play(LaggedStart(*[Create(m) for m in t], lag_ratio=0.1), run_time=0.5)
            self.caption(cap, color=items[idx][4], wait=0.9)
        self.caption("Ratio = count responses. Interval = time passes.", wait=1.4)
        self.caption("Variable schedules resist extinction best.", color=HI, wait=1.2)
        self.ending("Does the reward in your example depend on count or time?")
