import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "gov-how-a-bill-becomes-law",
    "title": "How a bill becomes a law",
    "courses": ["AP United States Government and Politics"],
    "unit": "Gov 2: Interactions Among Branches of Government",
    "ced_topics": ["2.2", "2.3", "2.4"],
    "concept": "A bill must pass both the House and the Senate in identical form, usually after committee work, and then be signed by the President; a vetoed bill can still become law if two-thirds of both chambers vote to override",
    "description": "A bill token moves along a path of boxes: introduced; committee, marked 'most bills die here'; House vote (majority); Senate vote (60 votes needed to end a filibuster); same text (a conference committee or amendments make the versions identical); and the President. It reaches a fork: the President signs it and it becomes law, or vetoes it, and a curved arrow shows that a two-thirds vote in both the House and the Senate overrides the veto.",
    "tags": ["how a bill becomes a law", "legislative process", "committees", "House Rules Committee", "filibuster and cloture", "conference committee", "presidential veto", "veto override", "pocket veto", "Congress"],
    "aliases": ["steps for a bill to become law", "what happens if the president vetoes a bill", "where do most bills die"],
    "example": "a bill passing committee, the House, the Senate and conference, then signed or vetoed and overridden by 2/3",
}


class GovHowABillBecomesLaw(BoardScene):
    def construct(self):
        self.title("How a bill becomes a law")
        top = ["introduced", "committee", "House vote", "Senate vote"]
        bot = ["same text\n(conference)", "President"]
        tb = VGroup(*[box(t, C1, size=24, width=2.6, height=1.0) for t in top]).arrange(RIGHT, buff=0.55).move_to([0, 1.75, 0])
        bb = VGroup(box(bot[0], C1, size=24, width=2.6, height=1.0), box(bot[1], C3, size=24, width=2.6, height=1.0))
        bb[0].move_to([tb[3].get_center()[0], -0.25, 0])
        bb[1].move_to([tb[2].get_center()[0] - 0.4, -0.25, 0])
        arrows = VGroup(*[link(tb[i], tb[i + 1]) for i in range(3)], link(tb[3], bb[0]), link(bb[0], bb[1]))
        self.play(LaggedStart(*[FadeIn(b) for b in tb], lag_ratio=0.15), FadeIn(bb), run_time=1)
        self.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.15), run_time=0.8)
        bill = VGroup(Rectangle(width=0.55, height=0.4, color=HI, stroke_width=3).set_fill(HI, 0.6), )
        bill.move_to(tb[0].get_top() + UP * 0.35)
        self.play(FadeIn(bill))
        self.caption("A member of Congress introduces a bill.", wait=0.6)
        dead = T("most bills die here", 22, RED).next_to(tb[1], DOWN, buff=0.15)
        self.play(bill.animate.move_to(tb[1].get_top() + UP * 0.35), FadeIn(dead), run_time=0.8)
        self.caption("Committees study, amend, or kill it.", wait=0.8)
        rule = T("majority", 22, C2).next_to(tb[2], DOWN, buff=0.15)
        self.play(bill.animate.move_to(tb[2].get_top() + UP * 0.35), FadeIn(rule), run_time=0.8)
        fil = T("60 to end a filibuster", 22, C2).next_to(tb[3], DOWN, buff=0.15)
        self.play(bill.animate.move_to(tb[3].get_top() + UP * 0.35), FadeIn(fil), run_time=0.8)
        self.caption("Both chambers must pass it by majority vote.", color=C2, wait=0.8)
        self.play(bill.animate.move_to(bb[0].get_bottom() + DOWN * 0.35), run_time=0.8)
        self.caption("Both must pass the exact same version.", wait=0.6)
        self.play(bill.animate.move_to(bb[1].get_bottom() + DOWN * 0.35), run_time=0.8)
        law = box("LAW", C2, size=MID, width=1.6, height=0.8).move_to([-5.2, -1.3, 0])
        veto = box("veto", RED, size=SMALL, width=1.5, height=0.7).move_to([-2.4, -2.3, 0])
        sign = link(bb[1], law, color=C2, label="sign", size=22)
        va = link(bb[1], veto, color=RED)
        self.play(GrowArrow(sign[0]), FadeIn(sign[1]), FadeIn(law), run_time=0.8)
        self.caption("President signs: it becomes law.", color=C2, wait=0.8)
        self.play(GrowArrow(va), FadeIn(veto), run_time=0.6)
        over = CurvedArrow(veto.get_left() + LEFT * 0.05, law.get_bottom() + DOWN * 0.05, angle=-PI / 3, color=HI, stroke_width=4)
        ol = T("override: 2/3 of House and Senate", 22, HI).next_to(veto, RIGHT, buff=0.3)
        self.play(Create(over), FadeIn(ol), run_time=1)
        self.caption("Or vetoes it: 2/3 of both chambers can override.", color=HI, wait=1.4)
        self.ending("Which step is the bill in your question stuck at?")
