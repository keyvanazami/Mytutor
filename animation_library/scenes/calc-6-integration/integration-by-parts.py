import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "integration-by-parts",
    "title": "Integration by parts",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 6: Integration and accumulation of change",
    "ced_topics": ["6.11"],
    "concept": "integration by parts ∫ u dv = uv − ∫ v du, the product rule in reverse; choose u to get simpler when differentiated (LIATE)",
    "description": "The product rule (uv)′ = u′v + uv′ is integrated and rearranged into the parts formula, then applied to ∫ x eˣ dx with u = x, dv = eˣ dx, giving x eˣ − eˣ + C.",
    "tags": ["integration by parts", "by parts", "product rule in reverse", "LIATE", "u dv", "integration techniques"],
    "aliases": ["uv minus integral v du", "how to choose u", "integrate x e^x"],
    "example": "∫ x eˣ dx",
}


class IntegrationByParts(BoardScene):
    def construct(self):
        self.title("Integration by parts")
        steps = VGroup(
            T("(uv)′ = u′v + uv′", MID),
            T("uv = ∫ v du + ∫ u dv", MID),
            T("∫ u dv = uv − ∫ v du", BIG, HI),
        ).arrange(DOWN, buff=0.4).shift(UP * 1.4)
        self.play(Write(steps[0]))
        self.caption("Start from the product rule…", wait=1)
        self.play(Write(steps[1]))
        self.caption("…integrate both sides…", wait=1)
        self.play(Write(steps[2]))
        self.caption("…and rearrange.", wait=1.5)
        self.play(steps.animate.scale(0.7).to_edge(UP, buff=1.0))
        ex = VGroup(
            T("∫ x eˣ dx", MID),
            T("u = x   →   du = dx", MID, C2),
            T("dv = eˣ dx   →   v = eˣ", MID, C3),
            T("= x eˣ − ∫ eˣ dx = x eˣ − eˣ + C", MID, HI),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).next_to(steps, DOWN, buff=0.5)
        for e in ex:
            self.play(Write(e), run_time=1)
            self.wait(0.7)
        self.caption("Pick u to get simpler when differentiated (LIATE order).", color=HI, wait=2.5)
        self.ending("Which factor of yours gets simpler when differentiated?")
