import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "psych-serial-position",
    "title": "The serial position effect: primacy and recency",
    "courses": ["AP Psychology"],
    "unit": "Psych 2: Cognition",
    "ced_topics": ["2.6"],
    "concept": "When people recall a list, they remember the first items (primacy effect, rehearsed into long-term memory) and the last items (recency effect, still in short-term memory) better than the middle; after a delay the recency advantage disappears",
    "description": "A 15-word list is read and recall percentages are plotted by position, forming a U-shaped curve: the left end is labelled primacy (extra rehearsal, long-term memory), the right end recency (still in short-term memory), and a second curve for recall after a 30-second distracting delay keeps the primacy bump but loses the recency bump.",
    "tags": ["serial position effect", "primacy effect", "recency effect", "U-shaped curve", "free recall", "list learning", "short-term memory", "long-term memory", "rehearsal", "memory retrieval"],
    "aliases": ["why do I remember the first and last items", "what is the primacy effect", "why does recency disappear after a delay"],
    "example": "15-word list; recall about 70% at position 1, 35% in the middle, 80% at position 15; delayed recall loses the recency bump",
}


class PsychSerialPosition(BoardScene):
    def construct(self):
        self.title("The serial position effect")
        ax, nums = board_axes((0, 16, 5), (0, 100, 20), x_len=8.6, y_len=4.4, x_label="position in list",
                              y_label="% recalled", size=20)
        VGroup(ax, nums).move_to([-0.6, -0.15, 0])
        self.play(Create(ax), FadeIn(nums), run_time=0.8)
        imm = [70, 58, 50, 44, 40, 37, 35, 34, 35, 37, 41, 50, 62, 72, 80]
        dly = [68, 56, 48, 42, 38, 35, 34, 33, 33, 34, 34, 35, 35, 36, 36]
        d1 = VGroup(*[Dot(ax.c2p(i + 1, v), radius=0.08, color=C1) for i, v in enumerate(imm)])
        c1 = VMobject(color=C1, stroke_width=4).set_points_smoothly([ax.c2p(i + 1, v) for i, v in enumerate(imm)])
        self.caption("Hear 15 words, then recall as many as you can.", wait=0.2)
        self.play(LaggedStart(*[FadeIn(d, scale=0.5) for d in d1], lag_ratio=0.1), run_time=1.6)
        self.play(Create(c1), run_time=1)
        self.caption("First and last words are recalled best.", color=C1, wait=0.8)
        pz = SurroundingRectangle(VGroup(*d1[:3]), color=C3, buff=0.15)
        pl = T("primacy", SMALL, C3).next_to(pz, UP, buff=0.1)
        self.play(Create(pz), FadeIn(pl))
        self.caption("Primacy: early words got rehearsed into LTM.", color=C3, wait=1.0)
        rz = SurroundingRectangle(VGroup(*d1[-3:]), color=HI, buff=0.15)
        rl = T("recency", SMALL, HI).next_to(rz, UP, buff=0.1)
        self.play(Create(rz), FadeIn(rl))
        self.caption("Recency: last words are still in short-term memory.", color=HI, wait=1.0)
        d2 = VGroup(*[Dot(ax.c2p(i + 1, v), radius=0.07, color=C2) for i, v in enumerate(dly)])
        c2 = DashedVMobject(VMobject(color=C2, stroke_width=4).set_points_smoothly([ax.c2p(i + 1, v) for i, v in enumerate(dly)]),
                            num_dashes=40)
        leg = VGroup(T("recall right away", 22, C1), T("after a 30 s delay", 22, C2)).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        leg.move_to([4.8, 2.3, 0])
        self.play(FadeIn(leg[0]))
        self.play(FadeIn(d2), Create(c2), FadeIn(leg[1]), run_time=1.4)
        self.play(Indicate(rz, color=C2))
        self.caption("After a delay, recency fades but primacy stays.", color=C2, wait=1.4)
        self.ending("Which words in your list are primacy or recency?")
