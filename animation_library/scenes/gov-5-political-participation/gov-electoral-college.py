import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "gov-electoral-college",
    "title": "The Electoral College: winner-take-all and the path to 270",
    "courses": ["AP United States Government and Politics"],
    "unit": "Gov 5: Political Participation",
    "ced_topics": ["5.8"],
    "concept": "The President is chosen by 538 electors (one per House seat and Senate seat, plus 3 for D.C.); in 48 states and D.C. the statewide popular-vote winner takes all the state's electors (Maine and Nebraska split by district), a candidate needs a majority of 270, and narrow statewide wins can make the electoral result differ from the national popular vote",
    "description": "Three hypothetical states are drawn with 20, 16 and 12 electors and voter counts in the same proportion. Candidate X wins the first two 51% to 49% and Candidate Y wins the third 80% to 20%; each state's electors all slide to its winner, so X gets 36 of 48 electors (75%) with only about 43% of the popular vote. Then a 538-elector bar fills toward the 270 line, and a note explains that if no one reaches 270 the House chooses, one vote per state delegation.",
    "tags": ["Electoral College", "270 electoral votes", "winner-take-all", "538 electors", "popular vote vs electoral vote", "swing states", "Maine and Nebraska", "12th Amendment contingent election", "electing a president", "presidential elections"],
    "aliases": ["how does the electoral college work", "why do you need 270 electoral votes", "how can a candidate win the presidency without the popular vote"],
    "example": "states with 20, 16, 12 electors; X wins 51-49, 51-49, loses 20-80: X gets 75% of electors with about 43% of votes",
}


class GovElectoralCollege(BoardScene):
    def construct(self):
        self.title("The Electoral College")
        PX, PY = PURPLE_B, C3
        states = [("State 1", 20, 51), ("State 2", 16, 51), ("State 3", 12, 20)]
        xs = [-4.6, -1.6, 1.4]
        boxes = VGroup()
        for (name, ev, px), x in zip(states, xs):
            b = box(f"{name}\n{ev} electors", GREY_B, size=24, width=2.5, height=1.1).move_to([x, 1.9, 0])
            boxes.add(b)
        self.play(LaggedStart(*[FadeIn(b) for b in boxes], lag_ratio=0.2), run_time=0.9)
        key = VGroup(T("Candidate X", 24, PX), T("Candidate Y", 24, PY)).arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to([4.6, 2.0, 0])
        self.play(FadeIn(key))
        bars = VGroup()
        for (name, ev, px), x in zip(states, xs):
            w = 2.4
            bx = Rectangle(width=w * px / 100, height=0.4, stroke_width=0, fill_color=PX, fill_opacity=0.9)
            by = Rectangle(width=w * (100 - px) / 100, height=0.4, stroke_width=0, fill_color=PY, fill_opacity=0.9)
            VGroup(bx, by).arrange(RIGHT, buff=0).move_to([x, 0.85, 0])
            lab = T(f"{px}–{100 - px}", 22, CHALK).next_to(VGroup(bx, by), DOWN, buff=0.08)
            bars.add(VGroup(bx, by, lab))
        self.play(LaggedStart(*[FadeIn(b) for b in bars], lag_ratio=0.2), run_time=1)
        self.caption("Popular vote in each state: X wins two narrowly.", wait=0.8)
        tokens = VGroup()
        anims = []
        tx, ty = 0, 0
        for (name, ev, px), b, x in zip(states, boxes, xs):
            col = PX if px > 50 else PY
            g = VGroup(*[Square(side_length=0.16, stroke_width=0, fill_color=col, fill_opacity=1) for _ in range(ev)])
            g.arrange_in_grid(rows=2, buff=0.04).move_to([x, -0.3, 0])
            tokens.add(g)
            self.play(b[0].animate.set_stroke(col).set_fill(col, 0.25), FadeIn(g, shift=DOWN * 0.2), run_time=0.6)
        self.caption("Winner takes all of a state's electors.", color=HI, wait=0.8)
        res = VGroup(T("X: 36 of 48 electors (75%)", SMALL, PX), T("X: about 43% of the votes", SMALL, PX))
        res.arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to([4.6, 0.3, 0])
        fit_width(res, 4.0)
        self.play(FadeIn(res))
        self.caption("Electoral share can differ from popular share.", color=PX, wait=1.2)

        L = 11.0
        full = Rectangle(width=L, height=0.45, stroke_color=GREY_B, stroke_width=2).move_to([0, -1.75, 0])
        left = full.get_left()[0]
        fill = Rectangle(width=L * 270 / 538, height=0.45, stroke_width=0, fill_color=HI, fill_opacity=0.6)
        fill.move_to([left + L * 270 / 538 / 2, -1.75, 0])
        mark = Line([left + L * 270 / 538, -1.4, 0], [left + L * 270 / 538, -2.1, 0], color=RED, stroke_width=5)
        ml = T("270 to win", 24, RED).next_to(mark, UP, buff=0.05)
        tot = T("538 electors = 435 House + 100 Senate + 3 D.C.", 22, GREY_A).next_to(full, DOWN, buff=0.12)
        self.play(Create(full), FadeIn(tot), run_time=0.6)
        self.play(GrowFromEdge(fill, LEFT), Create(mark), FadeIn(ml), run_time=1.2)
        self.caption("Nationally, a majority of 538 means 270.", color=HI, wait=1.0)
        self.caption("No majority? The House picks: one vote per state.", wait=1.4)
        self.ending("Which states' electors decide the race in your question?")
