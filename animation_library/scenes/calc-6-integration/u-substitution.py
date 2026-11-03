import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "u-substitution",
    "title": "u-substitution: the chain rule in reverse",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 6: Integration and accumulation of change",
    "ced_topics": ["6.9"],
    "concept": "u-substitution: spot an inside function u whose derivative also appears, replace it and du, integrate in u, then substitute back (or change the limits)",
    "description": "In ∫ 2x cos(x²) dx the inside x² is boxed as u and 2x dx is matched to du, turning it into ∫ cos u du = sin u + C = sin(x²) + C; the chain-rule check closes the loop.",
    "tags": ["u-substitution", "substitution", "change of variables", "integration", "chain rule in reverse", "inside function", "du", "change the limits"],
    "aliases": ["u sub", "integrate by substitution", "what should u be"],
    "example": "∫ 2x cos(x²) dx",
}


class USubstitution(BoardScene):
    def construct(self):
        self.title("u-substitution")
        a = T("∫  cos(x²) · 2x dx", BIG).shift(UP * 1.8)
        self.play(Write(a))
        self.caption("Look for an inside function whose derivative is also there.", wait=1.2)
        inside = SurroundingRectangle(a[5:7], color=C2, buff=0.08)
        outside = SurroundingRectangle(a[9:13], color=C3, buff=0.08)
        self.play(Create(inside))
        u = T("u = x²", MID, C2).next_to(a, DOWN, buff=0.6).shift(LEFT * 2.2)
        du = T("du = 2x dx", MID, C3).next_to(a, DOWN, buff=0.6).shift(RIGHT * 2.2)
        self.play(Write(u))
        self.play(Create(outside), Write(du))
        self.caption("The 2x dx is exactly du.")
        b = T("=  ∫ cos u du", BIG, HI).next_to(VGroup(u, du), DOWN, buff=0.6)
        self.play(Write(b))
        self.caption("Now it is a basic integral in u.")
        c = T("=  sin u + C  =  sin(x²) + C", BIG, HI).next_to(b, DOWN, buff=0.45)
        self.play(Write(c))
        self.caption("Put x back in at the end (or change the limits for a definite integral).", wait=2)
        self.caption("Check: the chain rule on sin(x²) gives cos(x²) · 2x ✓", color=HI, wait=2.5)
        self.ending("What inside function has its derivative nearby in yours?")
