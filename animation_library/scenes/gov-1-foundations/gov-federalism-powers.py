import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "gov-federalism-powers",
    "title": "Federalism: enumerated, reserved and concurrent powers",
    "courses": ["AP United States Government and Politics"],
    "unit": "Gov 1: Foundations of American Democracy",
    "ced_topics": ["1.7", "1.8"],
    "concept": "Federalism divides power between the national and state governments: the Constitution lists enumerated (expressed) powers for the national government, the Tenth Amendment reserves other powers to the states, some powers are concurrent (shared), and the supremacy clause makes valid federal law win when the two conflict",
    "description": "Two overlapping circles, national and state, fill one power at a time: coin money, declare war and regulate interstate commerce fly into the national side (enumerated, Article I Section 8); run elections, set up local governments and issue licenses fly into the state side (reserved, 10th Amendment); taxing, borrowing and making courts land in the overlap (concurrent). A final arrow shows the supremacy clause: valid federal law overrides conflicting state law.",
    "tags": ["federalism", "enumerated powers", "expressed powers", "reserved powers", "concurrent powers", "Tenth Amendment", "supremacy clause", "necessary and proper clause", "national vs state power", "division of powers"],
    "aliases": ["what are concurrent powers", "examples of reserved powers", "difference between enumerated and reserved powers"],
    "example": "national: coin money, declare war; state: run elections, licenses; both: tax, borrow, courts",
}


class GovFederalismPowers(BoardScene):
    def construct(self):
        self.title("Federalism: who holds which power?")
        nat = Circle(radius=2.45, color=C1, stroke_width=4).set_fill(C1, 0.12).move_to([-1.9, -0.15, 0])
        st = Circle(radius=2.45, color=C2, stroke_width=4).set_fill(C2, 0.12).move_to([1.9, -0.15, 0])
        nl = T("national", MID, C1).move_to([-3.1, 2.6, 0])
        sl = T("state", MID, C2).move_to([3.1, 2.6, 0])
        self.play(Create(nat), Create(st), FadeIn(nl), FadeIn(sl), run_time=1)
        groups = [
            (["coin money", "declare war", "interstate commerce"], [-3.0, 0.1, 0], C1, "enumerated",
             "Enumerated powers: listed for Congress (Art. I, §8)."),
            (["run elections", "local governments", "licenses"], [3.0, 0.1, 0], C2, "reserved",
             "Reserved powers: kept by the states (10th Amend.)."),
            (["tax", "borrow", "courts"], [0, 0.1, 0], HI, "concurrent",
             "Concurrent powers: both levels share them."),
        ]
        for items, pos, col, kind, cap in groups:
            g = VGroup(*[T(t, 24, CHALK) for t in items]).arrange(DOWN, buff=0.22).move_to(pos)
            k = T(kind, SMALL, col).next_to(g, DOWN, buff=0.35)
            start = [0, -3.0, 0]
            self.play(LaggedStart(*[FadeIn(t, target_position=start) for t in g], lag_ratio=0.25), FadeIn(k), run_time=1.2)
            self.caption(cap, color=col, wait=1.0)
        sup = Arrow([-1.2, 2.05, 0], [1.2, 2.05, 0], buff=0, color=RED, stroke_width=6)
        supl = T("supremacy clause", 24, RED).next_to(sup, UP, buff=0.05)
        self.play(GrowArrow(sup), FadeIn(supl))
        self.caption("In a conflict, valid federal law wins.", color=RED, wait=1.4)
        self.ending("Which level holds the power in your question?")
