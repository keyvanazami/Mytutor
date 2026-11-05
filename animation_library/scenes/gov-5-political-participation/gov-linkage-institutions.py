import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "gov-linkage-institutions",
    "title": "Linkage institutions: how citizens connect to government",
    "courses": ["AP United States Government and Politics"],
    "unit": "Gov 5: Political Participation",
    "ced_topics": ["5.3", "5.6", "5.8", "5.12"],
    "concept": "Linkage institutions are the channels that carry people's preferences to policymakers and carry information back: political parties, interest groups, elections and the media",
    "description": "A 'people' box sits at the bottom and a 'government' box at the top, with four channels between them: political parties, interest groups, elections and the media. Dots for votes, demands and lobbying travel up each channel in turn while dots for information, policy and campaign messages travel back down, and each channel gets a one-line role: parties nominate candidates and organize, interest groups lobby and inform, elections choose officials, the media inform and set the agenda.",
    "tags": ["linkage institutions", "political parties", "interest groups", "elections", "media", "agenda setting", "lobbying", "political participation", "representation", "citizens and government"],
    "aliases": ["what are linkage institutions", "how do interest groups link people and government", "what role do political parties play"],
    "example": "parties, interest groups, elections and media as two-way channels",
}


class GovLinkageInstitutions(BoardScene):
    def construct(self):
        self.title("Linkage institutions")
        gov = box("government (Congress, President, agencies)", C1, size=SMALL, width=11.5, height=0.8).move_to([0, 2.3, 0])
        ppl = box("people (voters, citizens)", C2, size=SMALL, width=11.5, height=0.8).move_to([0, -2.25, 0])
        self.play(FadeIn(gov), FadeIn(ppl), run_time=0.8)
        self.caption("How do people's views reach government?", wait=0.6)
        chans = [("political\nparties", C3, "nominate, organize"), ("interest\ngroups", C4, "lobby, inform"),
                 ("elections", HI, "choose officials"), ("media", TEAL_B, "inform, set agenda")]
        xs = [-4.4, -1.45, 1.45, 4.4]
        boxes, roles = VGroup(), VGroup()
        for (name, col, role), x in zip(chans, xs):
            b = box(name, col, size=24, width=2.4, height=1.1).move_to([x, 0.35, 0])
            boxes.add(b)
            roles.add(T(role, 22, col).next_to(b, DOWN, buff=0.15))
        caps = ["Parties nominate candidates and organize government.",
                "Interest groups lobby and share expertise.",
                "Elections let voters choose and replace officials.",
                "Media inform the public and set the agenda."]
        for i, b in enumerate(boxes):
            col = chans[i][1]
            up = Arrow(ppl.get_top() + RIGHT * (xs[i] - 0.35), [xs[i] - 0.35, b.get_bottom()[1] - 0.45, 0], buff=0.05, color=col, stroke_width=4)
            up2 = Arrow([xs[i] - 0.35, b.get_top()[1], 0], gov.get_bottom() + RIGHT * (xs[i] - 0.35), buff=0.05, color=col, stroke_width=4)
            down = Arrow(gov.get_bottom() + RIGHT * (xs[i] + 0.35), [xs[i] + 0.35, b.get_top()[1], 0], buff=0.05, color=GREY_A, stroke_width=4)
            self.play(FadeIn(b), FadeIn(roles[i]), GrowArrow(up), GrowArrow(up2), GrowArrow(down), run_time=0.6)
            d1 = Dot(ppl.get_top() + RIGHT * (xs[i] - 0.35), radius=0.09, color=col)
            d2 = Dot(gov.get_bottom() + RIGHT * (xs[i] + 0.35), radius=0.09, color=GREY_A)
            self.play(d1.animate.move_to(gov.get_bottom() + RIGHT * (xs[i] - 0.35)),
                      d2.animate.move_to([xs[i] + 0.35, b.get_top()[1], 0]), run_time=0.7)
            self.play(FadeOut(d1), FadeOut(d2), run_time=0.2)
            self.caption(caps[i], color=col, wait=0.5)
        self.caption("Views go up; information and policy come back.", color=HI, wait=1.2)
        self.ending("Which linkage institution is in your question?")
