import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-replication-fork",
    "title": "DNA replication: leading and lagging strands",
    "courses": ["AP Biology"],
    "unit": "Bio 6: Gene Expression and Regulation",
    "ced_topics": ["6.2"],
    "concept": "Helicase opens the double helix; DNA polymerase can only add nucleotides to a 3′ end, so new DNA grows 5′ → 3′: the leading strand is made continuously toward the fork while the lagging strand is made away from it in Okazaki fragments, each started from an RNA primer laid by primase, with primers later replaced and the fragments joined by ligase",
    "description": "A replication fork: the parental duplex on the right opens at a helicase, and the two template strands (labelled 3′ and 5′ at their ends) separate. On the top template a new leading strand grows continuously from left to right toward the fork behind a polymerase. On the bottom template three Okazaki fragments are made one after another, each starting at a red RNA primer and growing leftward, away from the fork; then the primers are replaced and ligase seals the gaps (flashing yellow).",
    "tags": ["DNA replication", "replication fork", "leading strand", "lagging strand", "Okazaki fragments", "helicase", "DNA polymerase", "primase RNA primer", "ligase", "5 prime to 3 prime"],
    "aliases": ["why is the lagging strand made in pieces", "what does each enzyme do in DNA replication", "which direction does DNA polymerase work"],
    "example": "one fork: continuous leading strand, three Okazaki fragments on the lagging strand",
}


class BioReplicationFork(BoardScene):
    def construct(self):
        self.title("DNA replication fork")
        fx = 1.4
        top_t = VMobject(color=GREY_A, stroke_width=6).set_points_as_corners([[-6.2, 1.15, 0], [0.5, 1.15, 0], [fx, 0.18, 0], [6.4, 0.18, 0]])
        bot_t = VMobject(color=GREY_A, stroke_width=6).set_points_as_corners([[-6.2, -1.15, 0], [0.5, -1.15, 0], [fx, -0.18, 0], [6.4, -0.18, 0]])
        ends = VGroup(T("3′", SMALL, GREY_A).move_to([-6.45, 1.5, 0]), T("5′", SMALL, GREY_A).move_to([6.35, 0.55, 0]),
                      T("5′", SMALL, GREY_A).move_to([-6.45, -1.5, 0]), T("3′", SMALL, GREY_A).move_to([6.35, -0.55, 0]))
        rungs = VGroup(*[Line([x, 0.18, 0], [x, -0.18, 0], color=GREY_B, stroke_width=2) for x in np.arange(1.9, 6.3, 0.35)])
        self.play(Create(top_t), Create(bot_t), FadeIn(rungs), Write(ends), run_time=1.4)
        hel = RegularPolygon(6, color=C4).set_fill(C4, 0.6).scale(0.38).move_to([fx + 0.05, 0, 0])
        hl = T("helicase", SMALL, C4).move_to([fx + 1.2, 0.95, 0])
        self.play(FadeIn(hel), Write(hl))
        self.play(Rotate(hel, PI), run_time=0.6)
        self.caption("Helicase unzips the double helix at the fork.", wait=0.8)

        pol = Circle(0.26, color=C2).set_fill(C2, 0.5).move_to([-6.0, 0.72, 0])
        lead = Line([-6.0, 0.72, 0], [-5.99, 0.72, 0], color=C2, stroke_width=7)
        self.play(FadeIn(pol))
        self.caption("Polymerase adds nucleotides only to a 3′ end.", wait=0.4)
        self.play(lead.animate.put_start_and_end_on(np.array([-6.0, 0.72, 0]), np.array([0.4, 0.72, 0])),
                  pol.animate.move_to([0.4, 0.72, 0]), run_time=2.2, rate_func=linear)
        ll = T("leading strand (continuous) →", SMALL, C2).move_to([-2.8, 1.85, 0])
        l5 = T("5′", 22, C2).next_to(lead.get_start(), DOWN, buff=0.08)
        self.play(Write(ll), Write(l5))
        self.caption("Leading strand: one piece, toward the fork.", wait=0.6)

        frags = [(-6.0, -4.05), (-3.85, -1.9), (-1.7, 0.35)]
        pieces, primers = VGroup(), VGroup()
        for i, (a, b) in enumerate(frags):
            pr = Line([b - 0.45, -0.72, 0], [b, -0.72, 0], color=RED, stroke_width=9)
            self.play(Create(pr), run_time=0.4)
            seg = Line([b - 0.45, -0.72, 0], [b - 0.46, -0.72, 0], color=C3, stroke_width=7)
            self.add(seg)
            self.play(seg.animate.put_start_and_end_on(np.array([b - 0.45, -0.72, 0]), np.array([a, -0.72, 0])),
                      run_time=0.9, rate_func=linear)
            pieces.add(seg)
            primers.add(pr)
            if i == 0:
                self.caption("Lagging strand: short pieces, away from the fork.", wait=0.2)
        lg = T("← lagging strand: Okazaki fragments", SMALL, C3).move_to([-2.6, -1.85, 0])
        prl = T("RNA primers", SMALL, RED).move_to([3.0, -1.2, 0])
        self.play(Write(lg), Write(prl))
        self.caption("Primase lays an RNA primer to start each piece.", wait=0.8)
        self.play(*[p.animate.set_color(C3).set_stroke(width=7) for p in primers], FadeOut(prl), run_time=0.8)
        gaps = VGroup(*[Dot([x, -0.72, 0], radius=0.14, color=HI) for x in (-4.0, -1.85)])
        self.play(FadeIn(gaps, scale=2), run_time=0.5)
        joined = Line([-6.0, -0.72, 0], [0.35, -0.72, 0], color=C3, stroke_width=7)
        self.play(FadeOut(gaps), FadeIn(joined), FadeOut(pieces), FadeOut(primers), run_time=0.5)
        lig = T("ligase seals the gaps", SMALL, HI).move_to([3.4, -1.2, 0])
        self.play(Write(lig))
        self.caption("Primers are replaced; ligase joins the pieces.", wait=1.3)
        self.ending("Which strand or enzyme is your problem about?")
