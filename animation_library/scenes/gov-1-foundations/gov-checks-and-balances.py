import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "gov-checks-and-balances",
    "title": "Separation of powers and checks and balances",
    "courses": ["AP United States Government and Politics"],
    "unit": "Gov 1: Foundations of American Democracy",
    "ced_topics": ["1.6"],
    "concept": "The Constitution splits power among a legislative, an executive and a judicial branch and gives each branch ways to limit the others, so that no single branch can dominate (Federalist No. 51)",
    "description": "Three boxes, Congress, the President and the federal courts, form a triangle. Arrows appear one pair at a time with their checks: the President can veto bills and Congress can override with two-thirds of both chambers; the President nominates judges and the Senate confirms them; the courts can strike down laws and executive actions through judicial review, and Congress can impeach and remove the President or judges. A final caption ties it to Federalist No. 51.",
    "tags": ["checks and balances", "separation of powers", "veto", "veto override", "judicial review", "impeachment", "Senate confirmation", "Federalist 51", "three branches of government", "Marbury v. Madison"],
    "aliases": ["how does each branch check the others", "examples of checks and balances", "what is separation of powers"],
    "example": "veto and override, nomination and confirmation, judicial review, impeachment",
}


class GovChecksAndBalances(BoardScene):
    def construct(self):
        self.title("Checks and balances")
        leg = box("Congress\n(legislative)", C1, size=SMALL).move_to([0, 1.9, 0])
        exe = box("President\n(executive)", C3, size=SMALL).move_to([-4.6, -1.7, 0])
        jud = box("Courts\n(judicial)", C2, size=SMALL).move_to([4.6, -1.7, 0])
        self.play(FadeIn(leg), FadeIn(exe), FadeIn(jud), run_time=1)
        self.caption("Power is split among three branches.", wait=0.8)

        def edge(mob, toward):
            c = mob.get_center()
            d = np.array(toward) - c
            sx = mob.width / 2 / abs(d[0]) if abs(d[0]) > 1e-9 else np.inf
            sy = mob.height / 2 / abs(d[1]) if abs(d[1]) > 1e-9 else np.inf
            return c + d * min(sx, sy)

        def arrow(a, b, off, col):
            d = b.get_center() - a.get_center()
            d = d / np.linalg.norm(d)
            p = np.array([-d[1], d[0], 0]) * off
            s, e = edge(a, b.get_center()) + p, edge(b, a.get_center()) + p
            return Arrow(s, e, buff=0.15, color=col, stroke_width=5, max_tip_length_to_length_ratio=0.08)

        def lab(text, pos, col):
            return T(text, 24, col).move_to(pos)
        steps = [
            (arrow(exe, leg, 0.2, C3), lab("veto bills", [-3.6, 0.65, 0], C3),
             arrow(leg, exe, 0.2, C1), lab("override (2/3 vote)", [-1.55, -0.45, 0], C1),
             "President vetoes; Congress can override with 2/3."),
            (arrow(exe, jud, 0.2, C3), lab("nominates judges", [0, -1.2, 0], C3),
             arrow(leg, jud, -0.2, C1), lab("Senate confirms", [1.55, -0.45, 0], C1),
             "President nominates judges; the Senate confirms."),
            (arrow(jud, leg, -0.2, C2), lab("strike down laws", [3.75, 0.65, 0], C2),
             arrow(jud, exe, 0.2, C2), lab("rule actions unconstitutional", [0, -2.3, 0], C2),
             "Courts use judicial review on laws and actions."),
        ]
        for a1, l1, a2, l2, cap in steps:
            self.play(GrowArrow(a1), FadeIn(l1), run_time=0.8)
            self.play(GrowArrow(a2), FadeIn(l2), run_time=0.8)
            self.caption(cap, wait=1.0)
        self.caption("Congress can also impeach and remove officials.", color=C1, wait=1.0)
        self.caption("No branch can act completely alone.", color=HI, wait=1.2)
        self.caption("Ambition counters ambition (Federalist 51).", color=HI, wait=1.2)
        self.ending("Which branch is checking which in your example?")
