import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csp-iterative-development",
    "title": "The iterative development process",
    "courses": ["AP Computer Science Principles"],
    "unit": "CSP 1: Creative Development",
    "ced_topics": ["1.3"],
    "concept": "Programs are built through an iterative development process: investigate and reflect, design, prototype and test, then use feedback from testing and users to refine and revise in another pass",
    "description": "A dot travels round a four-step cycle (investigate and reflect, design, prototype, test) three times while a quiz app grows on the right: v1 has 5 questions, user feedback asks for a score, v2 adds a score, testing finds the score breaks when a question is skipped, and v3 fixes it.",
    "tags": ["iterative development", "development process", "investigate design prototype test", "user feedback", "refine and revise", "incremental development", "program design", "testing", "prototype"],
    "aliases": ["what is iterative development", "what are the steps of the development process", "difference between iterative and incremental"],
    "example": "a quiz app going from v1 to v3 through feedback and testing",
}


class CspIterativeDevelopment(BoardScene):
    def construct(self):
        self.title("Iterative development")
        g, boxes, arrows = cycle(["Investigate\n& reflect", "Design", "Prototype", "Test"], radius=2.0,
                                 colors=[C1, C4, C2, C3], size=SMALL)
        g.move_to([-2.8, 0.0, 0])
        self.play(LaggedStart(*[FadeIn(b, scale=0.9) for b in boxes], lag_ratio=0.15), run_time=1.0)
        self.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.15), run_time=0.8)
        self.caption("Development is a cycle, not a straight line.", wait=0.8)

        dot = Dot(boxes[0].get_center(), radius=0.14, color=HI)
        self.add(dot)
        cards = [("v1: 5 questions", C2), ("feedback: \"show a score\"", C1), ("v2: adds a score", C2),
                 ("test: skipping breaks it", C3), ("v3: skip fixed", C2)]
        made = VGroup()

        def card(i):
            t, c = cards[i]
            b = box(t, c, SMALL, width=4.4)
            b.move_to([4.4, 2.2 - 1.05 * i, 0])
            return b

        def lap(stops, rt=0.45):
            for k in stops:
                self.play(dot.animate.move_to(boxes[k].get_center()), Indicate(boxes[k], scale_factor=1.08), run_time=rt)

        lap([1, 2])
        c0 = card(0)
        self.play(FadeIn(c0, shift=LEFT * 0.3), run_time=0.5)
        made.add(c0)
        self.caption("Investigate, design, then build a first prototype.", wait=0.4)
        lap([3, 0])
        c1 = card(1)
        self.play(FadeIn(c1, shift=LEFT * 0.3), run_time=0.5)
        self.caption("Testing and user feedback start the next pass.", wait=0.6)
        lap([1, 2], 0.35)
        c2 = card(2)
        self.play(FadeIn(c2, shift=LEFT * 0.3), run_time=0.5)
        lap([3], 0.35)
        c3 = card(3)
        self.play(FadeIn(c3, shift=LEFT * 0.3), run_time=0.5)
        self.caption("Testing finds a bug, so go round again.", wait=0.4)
        lap([0, 1, 2], 0.3)
        c4 = card(4)
        self.play(FadeIn(c4, shift=LEFT * 0.3), run_time=0.5)
        self.caption("Each pass refines and revises the program.", wait=1.5)
        self.ending("Which step of the cycle is your project on now?")
