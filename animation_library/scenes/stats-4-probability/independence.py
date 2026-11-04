import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "independence",
    "title": "Independent events: P(A | B) = P(A)",
    "courses": ["AP Statistics"],
    "unit": "Stats 4: Probability, random variables and probability distributions",
    "ced_topics": ["4.6"],
    "concept": "Events are independent when knowing one happened does not change the chance of the other, P(A | B) = P(A); then P(A and B) = P(A) · P(B). Independent is not the same as mutually exclusive",
    "description": "A unit square area model: P(A) = 0.6 splits it one way, then B is split at the same 0.5 height in both columns so P(B | A) = P(B) and the A-and-B corner has area 0.6 × 0.5 = 0.3; then the split heights differ (0.7 and 0.2) to show dependent events.",
    "tags": ["independent events", "independence", "P(A and B) = P(A)P(B)", "multiplication rule for independent events", "dependent events", "area model", "check for independence", "independent vs mutually exclusive"],
    "aliases": ["how to check if events are independent", "are these events independent", "independent or mutually exclusive"],
    "example": "P(A) = 0.6, P(B) = 0.5 area model",
}


class Independence(BoardScene):
    def construct(self):
        self.title("Independent events")
        S = 4.4
        origin = np.array([-6.0, -2.6, 0])
        sq = Square(S, color=GREY_B).move_to(origin + np.array([S / 2, S / 2, 0]))
        self.play(Create(sq))
        split = Line(origin + RIGHT * S * 0.6, origin + RIGHT * S * 0.6 + UP * S, color=CHALK, stroke_width=3)
        la = T("A: 0.6", SMALL, C1).next_to(origin + RIGHT * S * 0.3, DOWN, buff=0.15)
        lna = T("not A: 0.4", SMALL, GREY_A).next_to(origin + RIGHT * S * 0.8, DOWN, buff=0.15)
        self.play(Create(split), Write(la), Write(lna))
        self.caption("Split the whole (area 1) by A.", wait=1)

        def b_parts(h_a, h_n):
            left = Rectangle(width=S * 0.6, height=S * h_a, fill_color=C2, fill_opacity=0.5, stroke_width=0)
            left.move_to(origin + np.array([S * 0.3, S * h_a / 2, 0]))
            right = Rectangle(width=S * 0.4, height=S * h_n, fill_color=C2, fill_opacity=0.3, stroke_width=0)
            right.move_to(origin + np.array([S * 0.8, S * h_n / 2, 0]))
            corner = left.copy().set_fill(HI, 0.6)
            return VGroup(left, right), corner

        parts, corner = b_parts(0.5, 0.5)
        lb = T("B shaded", SMALL, C2).next_to(sq, UP, buff=0.12)
        self.play(FadeIn(parts), Write(lb))
        panel = side_panel(T("P(B | A) = 0.5", MID, C2), T("P(B | not A) = 0.5", MID, C2), T("same either way → independent", SMALL, HI), center_x=3.2, width=6)
        self.play(Write(panel), run_time=1.5)
        self.caption("Knowing A happened doesn't change B's chance.", wait=1.3)
        prod = T("P(A and B) = 0.6 × 0.5 = 0.3", MID, HI)
        panel2 = side_panel(*[m.copy() for m in panel], prod, center_x=3.2, width=6)
        self.play(FadeIn(corner), ReplacementTransform(panel, VGroup(*panel2[:3])), Write(prod))
        self.caption("Independent: just multiply.", wait=1.5)

        parts2, corner2 = b_parts(0.7, 0.2)
        new = side_panel(T("P(B | A) = 0.7", MID, C3), T("P(B | not A) = 0.2", MID, C3),
                         T("different → dependent", SMALL, C3), T("P(A and B) = 0.6 × 0.7 = 0.42", MID, C3), center_x=3.2, width=6)
        self.play(Transform(parts, parts2), Transform(corner, corner2), ReplacementTransform(panel2, new), run_time=1.5)
        self.caption("Now A changes B's chance: use P(A) × P(B | A).", wait=1.5)
        self.caption("Mutually exclusive events are never independent (if both can happen).", color=HI, wait=2)
        self.ending("Check: does P(B | A) equal P(B)?")
