import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "psych-memory-model",
    "title": "The multi-store memory model: encoding, storage, retrieval",
    "courses": ["AP Psychology"],
    "unit": "Psych 2: Cognition",
    "ced_topics": ["2.3", "2.4", "2.5", "2.6"],
    "concept": "In the Atkinson-Shiffrin model, information passes from sensory memory to short-term (working) memory if it gets attention, is kept there by rehearsal, is encoded into long-term memory for storage, and is later retrieved back into working memory",
    "description": "Ten letters flash into a sensory-memory box; most fade within a second, the four that get attention move into short-term memory, a rehearsal loop keeps them active, two are encoded into long-term memory (storage), the rest are forgotten after about 20 seconds, and a retrieval arrow brings one stored item back into working memory.",
    "tags": ["memory model", "Atkinson-Shiffrin", "sensory memory", "short-term memory", "working memory", "long-term memory", "encoding", "storage", "retrieval", "rehearsal"],
    "aliases": ["what is the difference between short term and long term memory", "how does information get into long term memory", "encoding storage retrieval"],
    "example": "10 letters seen; 4 attended; 2 encoded into long-term memory",
}


class PsychMemoryModel(BoardScene):
    def construct(self):
        self.title("Encoding, storage, retrieval")
        s = box("sensory\nmemory", C1, size=SMALL, width=3.0, height=3.0).move_to([-4.6, 0.5, 0])
        w = box("short-term\n(working) memory", C2, size=SMALL, width=3.6, height=3.0).move_to([0, 0.5, 0])
        l = box("long-term\nmemory", C3, size=SMALL, width=3.0, height=3.0).move_to([4.6, 0.5, 0])
        for b in (s, w, l):
            b[1].move_to(b[0].get_top() + DOWN * 0.45)
        sub = VGroup(T("under 1 s", 20, GREY_A).next_to(s, DOWN, buff=0.12),
                     T("about 20 s, ~7 items", 20, GREY_A).next_to(w, DOWN, buff=0.12),
                     T("long-lasting", 20, GREY_A).next_to(l, DOWN, buff=0.12))
        a1 = Arrow(s.get_right(), w.get_left(), buff=0.08, color=GREY_A, stroke_width=4)
        a2 = Arrow(w.get_right() + UP * 0.4, l.get_left() + UP * 0.4, buff=0.08, color=GREY_A, stroke_width=4)
        a3 = Arrow(l.get_left() + DOWN * 0.5, w.get_right() + DOWN * 0.5, buff=0.08, color=HI, stroke_width=4)
        l1 = T("attention", 22, GREY_A).next_to(a1, UP, buff=0.05)
        l2 = T("encoding", 22, GREY_A).next_to(a2, UP, buff=0.05)
        l3 = T("retrieval", 22, HI).next_to(a3, DOWN, buff=0.05)
        self.play(FadeIn(s), FadeIn(w), FadeIn(l), FadeIn(sub), run_time=1)
        letters = "KQRTBMZPLX"
        r1 = VGroup(*[T(c, 28, CHALK) for c in letters[:5]]).arrange(RIGHT, buff=0.28)
        r2 = VGroup(*[T(c, 28, CHALK) for c in letters[5:]]).arrange(RIGHT, buff=0.28)
        VGroup(r1, r2).arrange(DOWN, buff=0.3).move_to(s[0].get_center() + DOWN * 0.45)
        items = VGroup(*r1, *r2)
        self.play(LaggedStart(*[FadeIn(i) for i in items], lag_ratio=0.05), run_time=0.8)
        self.caption("The senses take in a lot, but only briefly.", wait=0.6)
        keep = [0, 3, 5, 8]
        self.play(GrowArrow(a1), FadeIn(l1))
        self.play(*[FadeOut(items[i]) for i in range(10) if i not in keep],
                  *[items[i].animate.move_to(w[0].get_center() + np.array([-0.9 + 0.6 * k, -0.35, 0])).set_color(C2)
                    for k, i in enumerate(keep)], run_time=1.2)
        self.caption("Attended items move into short-term memory.", color=C2, wait=0.4)
        loop = Arc(radius=0.38, start_angle=-PI / 2, angle=1.6 * PI, color=C2, stroke_width=3).add_tip(tip_length=0.15)
        loop.move_to([-0.6, -2.1, 0])
        rl = T("rehearsal", 22, C2).next_to(loop, RIGHT, buff=0.15)
        self.play(Create(loop), FadeIn(rl), run_time=0.6)
        self.play(Rotate(loop, angle=TAU, about_point=loop.get_center()), run_time=0.8)
        self.caption("Rehearsal keeps them active.", color=C2, wait=0.5)
        self.play(GrowArrow(a2), FadeIn(l2))
        stored = [items[keep[0]], items[keep[2]]]
        self.play(stored[0].animate.move_to(l[0].get_center() + DOWN * 0.35 + LEFT * 0.4).set_color(C3),
                  stored[1].animate.move_to(l[0].get_center() + DOWN * 0.35 + RIGHT * 0.4).set_color(C3),
                  FadeOut(items[keep[1]]), FadeOut(items[keep[3]]), run_time=1.2)
        self.caption("Encoding moves some into long-term storage.", color=C3, wait=0.6)
        self.caption("The rest are forgotten from short-term memory.", wait=0.6)
        self.play(GrowArrow(a3), FadeIn(l3))
        copy = stored[0].copy()
        self.play(copy.animate.move_to(w[0].get_center() + DOWN * 0.35).set_color(HI), run_time=1)
        self.caption("Retrieval brings a stored memory back to use.", color=HI, wait=1.2)
        self.ending("Which stage fails in your example: encoding or retrieval?")
