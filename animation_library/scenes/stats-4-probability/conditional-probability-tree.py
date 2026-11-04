import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "conditional-probability-tree",
    "title": "Conditional probability with a tree diagram",
    "courses": ["AP Statistics"],
    "unit": "Stats 4: Probability, random variables and probability distributions",
    "ced_topics": ["4.5", "4.6"],
    "concept": "P(A | B) = P(A and B) / P(B); a tree diagram multiplies along branches for 'and' probabilities, adds the branches that end in B for P(B), and then divides to reverse the condition",
    "description": "20% of students ride the bus; 30% of bus riders and 10% of the others are late. The tree multiplies along branches (0.06 and 0.08), adds them for P(late) = 0.14, then P(bus | late) = 0.06/0.14 ≈ 0.43.",
    "tags": ["conditional probability", "P(A given B)", "tree diagram", "multiplication rule", "general multiplication rule", "total probability", "Bayes", "reverse conditional", "given that"],
    "aliases": ["probability given that", "tree diagram probability", "given they were late what is the probability"],
    "example": "20% ride the bus, 30% of riders late, 10% of others late; P(bus | late)",
}


class ConditionalProbabilityTree(BoardScene):
    def construct(self):
        self.title("Conditional probability: tree diagrams")
        root = Dot([-6.0, -0.3, 0], color=CHALK)
        n_bus, n_not = np.array([-3.6, 1.4, 0]), np.array([-3.6, -2.0, 0])
        leaves = [np.array([-1.0, y, 0]) for y in (2.2, 0.6, -1.2, -2.8)]
        def br(p, q, lab, col=CHALK, up=True):
            ln = Line(p, q, color=col, stroke_width=3)
            t = T(lab, SMALL, col).move_to(ln.get_center() + (UP if up else DOWN) * 0.3)
            return VGroup(ln, t)
        b1 = br(root.get_center(), n_bus, "0.2", C1)
        b2 = br(root.get_center(), n_not, "0.8", GREY_A, up=False)
        l1, l2 = T("bus", SMALL, C1).next_to(n_bus, UP, buff=0.1), T("no bus", SMALL, GREY_A).next_to(n_not, DOWN, buff=0.1)
        self.play(FadeIn(root), Create(b1), Create(b2), Write(l1), Write(l2), run_time=1.3)
        self.caption("First branch: bus or not.", wait=0.8)
        c1 = br(n_bus, leaves[0], "0.3", C3)
        c2 = br(n_bus, leaves[1], "0.7", GREY_A, up=False)
        c3 = br(n_not, leaves[2], "0.1", C3)
        c4 = br(n_not, leaves[3], "0.9", GREY_A, up=False)
        self.play(Create(c1), Create(c2), Create(c3), Create(c4), run_time=1.3)
        self.caption("Second branch: late, given which way they came.", wait=1)

        ends = [("late: 0.2 × 0.3 = 0.06", C3), ("on time: 0.14", GREY_A), ("late: 0.8 × 0.1 = 0.08", C3), ("on time: 0.72", GREY_A)]
        labs = VGroup(*[T(s, SMALL, c).next_to(leaves[i], RIGHT, buff=0.15) for i, (s, c) in enumerate(ends)])
        self.play(LaggedStart(*[Write(l) for l in labs], lag_ratio=0.3), run_time=1.8)
        self.caption("Multiply along each path for 'and'.", wait=1.2)

        total = T("P(late) = 0.06 + 0.08 = 0.14", SMALL, C3)
        total.move_to([0, 1.3, 0]).align_to([6.9, 0, 0], RIGHT)
        self.play(Indicate(labs[0], color=C3), Indicate(labs[2], color=C3), Write(total), run_time=1.2)
        self.caption("Add the paths that end in 'late'.", wait=1.2)
        ans = row(T("P(bus | late) =", SMALL, HI), frac("0.06", "0.14", SMALL, HI), T("≈ 0.43", SMALL, HI))
        ans.next_to(total, DOWN, buff=0.35).align_to([6.9, 0, 0], RIGHT)
        self.play(Write(ans), run_time=1.2)
        self.caption("Given late: the bus part over all the late part.", color=HI, wait=2)
        self.ending("'Given' tells you what goes in the denominator.")
