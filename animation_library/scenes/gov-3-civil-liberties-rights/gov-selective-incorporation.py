import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "gov-selective-incorporation",
    "title": "Selective incorporation through the Fourteenth Amendment",
    "courses": ["AP United States Government and Politics"],
    "unit": "Gov 3: Civil Liberties and Civil Rights",
    "ced_topics": ["3.7"],
    "concept": "The Bill of Rights originally limited only the national government (Barron v. Baltimore, 1833); through the due process clause of the Fourteenth Amendment (1868) the Supreme Court has applied most of those rights to the states one case at a time, a process called selective incorporation",
    "description": "An arrow from the row of Bill of Rights blocks reaches only a 'national government' box while a 'state governments' box sits uncovered (Barron v. Baltimore, 1833). A 14th Amendment due process pipe (1868) is drawn between them, and rights then flow through it one case at a time, each block lighting up over the states: speech (Gitlow v. New York, 1925), unreasonable searches (Mapp v. Ohio, 1961), right to counsel (Gideon v. Wainwright, 1963), right to bear arms (McDonald v. Chicago, 2010). A closing note says most rights now apply to the states through other cases too, but a few do not (e.g. the Third Amendment, grand juries).",
    "tags": ["selective incorporation", "Fourteenth Amendment", "due process clause", "McDonald v. Chicago", "Gideon v. Wainwright", "Bill of Rights and the states", "Barron v. Baltimore", "Gitlow v. New York", "Mapp v. Ohio", "civil liberties"],
    "aliases": ["what is selective incorporation", "how does the Bill of Rights apply to states", "why does McDonald v. Chicago matter"],
    "example": "Gitlow (1925), Mapp (1961), Gideon (1963), McDonald (2010)",
}


class GovSelectiveIncorporation(BoardScene):
    def construct(self):
        self.title("Selective incorporation")
        rights = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th"]
        bor = VGroup(*[box(r, C1, size=24, width=0.95, height=0.6) for r in rights]).arrange(RIGHT, buff=0.12)
        bl = T("Bill of Rights", SMALL, C1)
        fit_width(VGroup(bl, bor).arrange(RIGHT, buff=0.25), 12.5).move_to([0, 2.2, 0])
        nat = box("national\ngovernment", C1, size=SMALL, width=3.4, height=1.1).move_to([-4.4, 0.6, 0])
        st = box("state\ngovernments", GREY_B, size=SMALL, width=3.4, height=1.1).move_to([4.4, 0.6, 0])
        shield = Arrow([nat.get_center()[0], bor.get_bottom()[1], 0], nat.get_top(), buff=0.1, color=C1, stroke_width=5)
        self.play(FadeIn(bor), FadeIn(bl), run_time=0.8)
        self.play(FadeIn(nat), FadeIn(st), GrowArrow(shield), run_time=0.8)
        barron = T("Barron v. Baltimore (1833)", 24, GREY_A).next_to(st, DOWN, buff=0.15)
        self.play(FadeIn(barron))
        self.caption("At first, they limited only the national government.", wait=1.0)
        pipe = VGroup(Rectangle(width=2.6, height=0.55, color=HI, stroke_width=3).set_fill(HI, 0.2).move_to([0, 0.6, 0]),
                      T("14th Amend.", 22, HI).move_to([0, 0.6, 0]))
        pl = T("due process clause (1868)", 22, HI).next_to(pipe, DOWN, buff=0.12)
        self.play(FadeIn(pipe), FadeIn(pl), FadeOut(barron), run_time=0.8)
        self.caption("The 14th Amendment says states can't deny due process.", color=HI, wait=0.8)
        cases = [(0, "Gitlow v. New York (1925): speech"), (3, "Mapp v. Ohio (1961): searches"),
                 (5, "Gideon v. Wainwright (1963): lawyer"), (1, "McDonald v. Chicago (2010): guns")]
        log = VGroup()
        for i, (k, text) in enumerate(cases):
            line = T(text, 24, C2).move_to([3.4, -0.6 - 0.48 * i, 0])
            fit_width(line, 6.4)
            tok = bor[k].copy()
            path = VMobject().set_points_smoothly([bor[k].get_center(), [-1.6, 1.3, 0], pipe.get_center(), [2.0, 1.2, 0], st.get_top() + UP * 0.1])
            self.play(MoveAlongPath(tok, path), run_time=0.9)
            self.play(FadeOut(tok), bor[k][0].animate.set_fill(C2, 0.6).set_stroke(C2), FadeIn(line), run_time=0.5)
            log.add(line)
            if i == 0:
                self.caption("The Court applies rights to states case by case.", color=C2, wait=0.6)
        self.play(st[0].animate.set_stroke(C2), run_time=0.4)
        grey = VGroup(bor[2], bor[6])
        self.play(Indicate(grey, color=GREY_B))
        self.caption("Most rights now apply to states; a few don't (e.g. 3rd).", wait=1.2)
        self.ending("Is the government in your case national or state?")
