import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "addition-rule-venn",
    "title": "The addition rule and mutually exclusive events (Venn diagram)",
    "courses": ["AP Statistics"],
    "unit": "Stats 4: Probability, random variables and probability distributions",
    "ced_topics": ["4.3", "4.4", "4.6"],
    "concept": "P(A or B) = P(A) + P(B) − P(A and B): the overlap is counted twice so it is subtracted once; mutually exclusive events have no overlap so their probabilities just add",
    "description": "In a class of 30, 18 play a sport and 12 play music with 5 doing both: the Venn circles fill in (13, 5, 7, 5 outside), adding 18 + 12 double counts the middle, so P(sport or music) = (18 + 12 − 5)/30 = 25/30; then two circles pulled apart show the mutually exclusive case.",
    "tags": ["addition rule", "general addition rule", "P(A or B)", "union", "intersection", "Venn diagram", "mutually exclusive", "disjoint events", "complement", "double counting"],
    "aliases": ["probability of A or B", "or probability", "what does mutually exclusive mean"],
    "example": "30 students, 18 sport, 12 music, 5 both",
}


class AdditionRuleVenn(BoardScene):
    def construct(self):
        self.title("The addition rule")
        box = Rectangle(width=7.2, height=4.4, color=GREY_B).move_to([-2.8, -0.2, 0])
        a = Circle(1.5, color=C1, fill_opacity=0.25).move_to([-3.75, -0.2, 0])
        b = Circle(1.5, color=C2, fill_opacity=0.25).move_to([-1.85, -0.2, 0])
        la = T("Sport 18", SMALL, C1).next_to(a, UP, buff=0.1).shift(LEFT * 0.4)
        lb = T("Music 12", SMALL, C2).next_to(b, UP, buff=0.1).shift(RIGHT * 0.4)
        tot = T("30 students", SMALL, GREY_A).next_to(box, DOWN, buff=0.1, aligned_edge=RIGHT)
        self.play(Create(box), Write(tot), run_time=0.8)
        self.play(Create(a), Create(b), Write(la), Write(lb), run_time=1.2)
        n_only_a = T("13", MID).move_to([-4.4, -0.2, 0])
        n_both = T("5", MID, HI).move_to([-2.8, -0.2, 0])
        n_only_b = T("7", MID).move_to([-1.2, -0.2, 0])
        n_out = T("5", MID, GREY_A).move_to([-5.7, -1.9, 0])
        self.play(Write(n_both))
        self.caption("5 do both: they sit in the overlap.", wait=1)
        self.play(Write(n_only_a), Write(n_only_b), Write(n_out))
        self.caption("13 only sport, 7 only music, 5 neither.", wait=1.2)

        s1 = T("18 + 12 = 30?", MID, C3)
        panel = side_panel(s1, center_x=3.9)
        self.play(Write(panel), Indicate(n_both, color=C3, scale_factor=1.6), run_time=1.2)
        self.caption("Adding the circles counts the overlap twice.", wait=1.3)
        rule = T("P(A or B) = P(A) + P(B) − P(A and B)", SMALL, HI)
        calc = row(frac("18 + 12 − 5", "30", MID), T("=", MID), frac("25", "30", MID, HI), T("≈ 0.83", MID, HI))
        panel2 = side_panel(s1.copy(), rule, calc, center_x=3.9)
        self.play(ReplacementTransform(panel, panel2[0]), Write(panel2[1]), run_time=1)
        self.play(Write(panel2[2]), run_time=1)
        self.caption("Subtract the overlap once.", wait=1.5)

        self.play(FadeOut(VGroup(n_only_a, n_both, n_only_b, n_out, la, lb)), run_time=0.5)
        self.play(a.animate.shift(LEFT * 0.5).scale(0.8), b.animate.shift(RIGHT * 0.9).scale(0.8), run_time=1.2)
        me = T("mutually exclusive: no overlap,", SMALL, C2)
        me2 = T("so P(A or B) = P(A) + P(B)", SMALL, C2)
        panel3 = side_panel(*[m.copy() for m in panel2], me, me2, center_x=3.9)
        self.play(ReplacementTransform(panel2, VGroup(*panel3[:3])), Write(VGroup(me, me2)))
        self.caption("Can't happen together? Then nothing to subtract.", color=HI, wait=2)
        self.ending("Find the overlap first: is there one?")
