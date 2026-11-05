import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "psych-synapse-reuptake",
    "title": "Synaptic transmission and reuptake",
    "courses": ["AP Psychology"],
    "unit": "Psych 1: Biological Bases of Behavior",
    "ced_topics": ["1.3"],
    "concept": "Neurotransmitters released from the terminal button cross the synaptic gap, bind to receptor sites on the receiving neuron, and are then cleared, largely by reuptake into the sending neuron; drugs such as SSRIs act by blocking reuptake",
    "description": "A terminal button sits above a receiving dendrite: vesicles release neurotransmitter dots that drift across the synaptic gap and lock into receptor sites, then most dots float back up into a reuptake channel; next an SSRI blocks the channel, so the dots stay in the gap and keep reaching the receptors longer.",
    "tags": ["synapse", "neurotransmitter", "reuptake", "receptor sites", "terminal button", "vesicles", "SSRI", "agonist antagonist", "synaptic gap", "serotonin"],
    "aliases": ["what is reuptake", "how do SSRIs work", "how do neurons communicate across the synapse"],
    "example": "serotonin released, bound, taken back up; then reuptake blocked by an SSRI",
}


class PsychSynapseReuptake(BoardScene):
    def construct(self):
        self.title("The synapse and reuptake")
        cx = -2.2
        # sending neuron: terminal button (a dome opening downward)
        pre = VMobject(color=C1, stroke_width=4)
        pre.set_points_smoothly([[cx - 3.0, 2.8, 0], [cx - 2.8, 1.4, 0], [cx - 1.5, 0.75, 0], [cx, 0.6, 0],
                                 [cx + 1.5, 0.75, 0], [cx + 2.8, 1.4, 0], [cx + 3.0, 2.8, 0]])
        pre_lab = T("sending neuron", SMALL, C1).move_to([cx, 2.45, 0])
        post = Line([cx - 3.2, -1.3, 0], [cx + 3.2, -1.3, 0], color=C2, stroke_width=4)
        post_lab = T("receiving neuron", SMALL, C2).move_to([cx, -2.2, 0])
        receptors = VGroup()
        rx = [cx - 1.6, cx - 0.5, cx + 0.6, cx + 1.7]
        for x in rx:
            cup = VMobject(color=C2, stroke_width=4).set_points_as_corners(
                [[x - 0.3, -0.85, 0], [x - 0.3, -1.3, 0], [x + 0.3, -1.3, 0], [x + 0.3, -0.85, 0]])
            receptors.add(cup)
        gap_lab = T("synaptic gap", 22, GREY_A).move_to([cx + 3.9, -0.2, 0])
        gap_ar = Arrow(gap_lab.get_left(), [cx + 2.4, -0.25, 0], buff=0.1, color=GREY_A, stroke_width=3,
                       max_tip_length_to_length_ratio=0.2)
        # reuptake channel on the right of the button
        chan_x = cx + 2.3
        chan = VGroup(Line([chan_x - 0.25, 1.35, 0], [chan_x - 0.25, 0.85, 0], color=C3, stroke_width=6),
                      Line([chan_x + 0.25, 1.55, 0], [chan_x + 0.25, 1.05, 0], color=C3, stroke_width=6))
        chan_lab = T("reuptake", 22, C3).move_to([chan_x + 1.8, 1.45, 0])
        vesicles = VGroup(*[Circle(radius=0.32, color=HI, stroke_width=3).move_to([x, 1.45, 0]) for x in (cx - 1.0, cx + 0.2)])
        self.play(Create(pre), Create(post), FadeIn(pre_lab), FadeIn(post_lab), run_time=1)
        self.play(Create(receptors), Create(chan), FadeIn(chan_lab), FadeIn(gap_lab), GrowArrow(gap_ar),
                  FadeIn(vesicles), run_time=1)
        rng = np.random.default_rng(3)
        steps = [T("1  release", SMALL, HI), T("2  bind to receptors", SMALL, C2), T("3  reuptake", SMALL, C3)]
        panel = side_panel(*steps, center_x=5.1, width=3.2, top=2.6, buff=0.35)

        def dots_in_vesicles():
            g = VGroup()
            for v in vesicles:
                for k in range(4):
                    a = k * TAU / 4 + 0.4
                    g.add(Dot(v.get_center() + 0.14 * np.array([np.cos(a), np.sin(a), 0]), radius=0.09, color=HI))
            return g
        nt = dots_in_vesicles()
        self.play(FadeIn(nt), run_time=0.4)
        self.play(FadeIn(panel[0]), run_time=0.3)
        self.caption("Vesicles release neurotransmitter into the gap.", wait=0.3)
        spots = [[cx + rng.uniform(-2.2, 2.2), rng.uniform(-0.6, 0.3), 0] for _ in nt]
        self.play(*[d.animate.move_to(p) for d, p in zip(nt, spots)], run_time=1.3)
        bound = [0, 3, 5, 6]
        self.play(*[nt[i].animate.move_to([rx[j], -1.1, 0]) for j, i in enumerate(bound)],
                  *[r.animate.set_color(HI) for r in receptors], run_time=1)
        self.play(FadeIn(panel[1]), run_time=0.3)
        self.caption("They bind to receptor sites: the message passes.", color=C2, wait=1.0)

        free = [i for i in range(len(nt)) if i not in bound]
        self.play(*[nt[i].animate.move_to([cx + rng.uniform(-2, 2), rng.uniform(-0.6, 0.2), 0]) for i in bound],
                  *[r.animate.set_color(C2) for r in receptors], run_time=0.7)
        self.play(LaggedStart(*[nt[i].animate.move_to([chan_x, 1.2, 0]) for i in range(len(nt))], lag_ratio=0.08),
                  run_time=1.6)
        self.play(FadeOut(nt), run_time=0.3)
        self.play(FadeIn(panel[2]), run_time=0.3)
        self.caption("Reuptake: the sender pulls them back in.", color=C3, wait=1.0)

        block = VGroup(Line([chan_x - 0.35, 0.75, 0], [chan_x + 0.35, 1.65, 0], color=RED, stroke_width=8),
                       Line([chan_x - 0.35, 1.65, 0], [chan_x + 0.35, 0.75, 0], color=RED, stroke_width=8))
        ssri = T("SSRI", SMALL, RED).move_to([chan_x + 1.6, 0.95, 0])
        note = T("SSRI blocks step 3", SMALL, RED).next_to(panel, DOWN, buff=0.45).align_to(panel, LEFT)
        self.play(Create(block), FadeIn(ssri), FadeIn(note), run_time=0.7)
        nt2 = dots_in_vesicles()
        self.play(FadeIn(nt2), run_time=0.3)
        self.play(*[d.animate.move_to([cx + rng.uniform(-2.2, 2.2), rng.uniform(-0.6, 0.3), 0]) for d in nt2], run_time=1)
        self.caption("An SSRI blocks reuptake of serotonin...", color=RED, wait=0.3)
        for _ in range(2):
            self.play(*[nt2[i].animate.move_to([rx[j], -1.1, 0]) for j, i in enumerate((0, 2, 5, 7))],
                      *[r.animate.set_color(HI) for r in receptors], run_time=0.6)
            self.play(*[d.animate.move_to([cx + rng.uniform(-2.2, 2.2), rng.uniform(-0.6, 0.3), 0]) for d in nt2],
                      *[r.animate.set_color(C2) for r in receptors], run_time=0.6)
        self.caption("...so it stays in the gap and acts longer.", color=HI, wait=1.4)
        self.ending("In your problem, which step does the drug change?")
