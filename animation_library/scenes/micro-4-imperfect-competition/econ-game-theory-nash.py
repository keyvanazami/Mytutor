import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-game-theory-nash",
    "title": "Game theory: dominant strategies and Nash equilibrium in a payoff matrix",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 4: Imperfect Competition",
    "ced_topics": ["4.5"],
    "concept": "In a payoff matrix, find each player's best response to each choice of the other by comparing that player's own payoffs; a strategy that is best whatever the rival does is dominant, and a cell where both players are best-responding is a Nash equilibrium, which in a prisoner's dilemma is worse for both than cooperating",
    "description": "Two firms choose a high or low price; payoffs (A, B) are (10, 10), (2, 12), (12, 2), (5, 5) in thousands of dollars. For each of B's columns A's better payoff is underlined (12 over 10, 5 over 2), so Low is dominant for A; the same is done for B across rows; the only cell with both payoffs underlined, (Low, Low) = (5, 5), lights up as the Nash equilibrium, while (High, High) = (10, 10) would be better for both.",
    "tags": ["game theory", "payoff matrix", "Nash equilibrium", "dominant strategy", "prisoner's dilemma", "oligopoly", "best response", "collusion", "cartel", "strategic interdependence"],
    "aliases": ["how to find the Nash equilibrium in a payoff matrix", "does this firm have a dominant strategy", "why don't oligopolies cooperate"],
    "example": "(High, High) 10, 10; (High, Low) 2, 12; (Low, High) 12, 2; (Low, Low) 5, 5",
}


class EconGameTheoryNash(BoardScene):
    def construct(self):
        self.title("Payoff matrix and Nash equilibrium")
        pay = {(0, 0): (10, 10), (0, 1): (2, 12), (1, 0): (12, 2), (1, 1): (5, 5)}
        w, h = 3.0, 1.6
        org = np.array([-2.4, 0.4, 0])
        cells, a_t, b_t = {}, {}, {}
        grid = VGroup()
        for (r, c), (pa, pb) in pay.items():
            ctr = org + np.array([c * w, -r * h, 0])
            rect = Rectangle(width=w, height=h, stroke_color=GREY_B, stroke_width=3).move_to(ctr)
            ta = T(str(pa), MID, C1).move_to(ctr + LEFT * 0.5)
            tb = T(str(pb), MID, C2).move_to(ctr + RIGHT * 0.5)
            comma = T(",", MID).move_to(ctr + DOWN * 0.1)
            cells[(r, c)], a_t[(r, c)], b_t[(r, c)] = rect, ta, tb
            grid.add(rect, ta, tb, comma)
        ha = T("Firm A", SMALL, C1).move_to(org + np.array([-w / 2 - 1.5, -h / 2, 0]))
        rl = VGroup(T("High", SMALL, C1).next_to(cells[(0, 0)], LEFT, buff=0.15), T("Low", SMALL, C1).next_to(cells[(1, 0)], LEFT, buff=0.15))
        hb = T("Firm B", SMALL, C2).move_to(org + np.array([w / 2, h / 2 + 0.85, 0]))
        cl = VGroup(T("High", SMALL, C2).next_to(cells[(0, 0)], UP, buff=0.12), T("Low", SMALL, C2).next_to(cells[(0, 1)], UP, buff=0.12))
        ha.next_to(rl, LEFT, buff=0.3)
        self.play(Create(VGroup(*cells.values())), FadeIn(hb), FadeIn(cl), FadeIn(ha), FadeIn(rl), run_time=1)
        self.play(LaggedStart(*[FadeIn(m) for m in grid if not isinstance(m, Rectangle)], lag_ratio=0.05), run_time=1)
        self.caption("Payoffs (A, B) in thousands of dollars.", wait=0.8)

        def under(t, col):
            return Line(t.get_corner(DL) + DOWN * 0.08, t.get_corner(DR) + DOWN * 0.08, color=col, stroke_width=5)
        self.caption("If B goes High, A compares 10 and 12...", color=C1, wait=0)
        box = SurroundingRectangle(VGroup(cells[(0, 0)], cells[(1, 0)]), color=C1, buff=0.05)
        self.play(Create(box), Indicate(a_t[(0, 0)], color=C1), Indicate(a_t[(1, 0)], color=C1))
        u1 = under(a_t[(1, 0)], C1)
        self.play(Create(u1))
        self.caption("If B goes Low, A compares 2 and 5.", color=C1, wait=0)
        box2 = SurroundingRectangle(VGroup(cells[(0, 1)], cells[(1, 1)]), color=C1, buff=0.05)
        self.play(ReplacementTransform(box, box2))
        u2 = under(a_t[(1, 1)], C1)
        self.play(Create(u2), FadeOut(box2))
        self.caption("Low wins either way: A has a dominant strategy.", color=C1, wait=1.2)

        self.caption("Same for B, comparing B's payoffs across each row.", color=C2, wait=0)
        box3 = SurroundingRectangle(VGroup(cells[(0, 0)], cells[(0, 1)]), color=C2, buff=0.05)
        self.play(Create(box3))
        u3 = under(b_t[(0, 1)], C2)
        self.play(Create(u3))
        box4 = SurroundingRectangle(VGroup(cells[(1, 0)], cells[(1, 1)]), color=C2, buff=0.05)
        self.play(ReplacementTransform(box3, box4))
        u4 = under(b_t[(1, 1)], C2)
        self.play(Create(u4), FadeOut(box4))
        self.wait(0.5)
        ne = cells[(1, 1)].copy().set_fill(HI, 0.3).set_stroke(HI, 6)
        nel = T("Nash equilibrium", SMALL, HI).next_to(cells[(1, 1)], RIGHT, buff=0.2)
        self.play(FadeIn(ne), Write(nel))
        self.caption("Both underlined: no one wants to switch alone.", color=HI, wait=1.4)
        co = cells[(0, 0)].copy().set_stroke(C3, 6)
        col = T("both better off", 22, C3).next_to(cells[(0, 1)], RIGHT, buff=0.2)
        self.play(Create(co), Write(col))
        self.caption("Yet (High, High) beats (5, 5): a prisoner's dilemma.", color=C3, wait=1.6)
        self.ending("Underline each player's best reply in your matrix.")
