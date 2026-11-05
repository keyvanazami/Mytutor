import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-phylogenetic-tree",
    "title": "Reading a cladogram: shared derived traits and common ancestors",
    "courses": ["AP Biology"],
    "unit": "Bio 7: Natural Selection",
    "ced_topics": ["7.9"],
    "concept": "A cladogram groups organisms by shared derived characters; each node is a common ancestor, relatedness is read from how recently two lineages share a node (not from how close their tips sit), the outgroup lacks the derived traits, and rotating branches about a node does not change relationships",
    "description": "A ladder cladogram of lancelet (outgroup), lamprey, tuna, frog, lizard and mouse grows from its root. Derived traits appear as ticks on the trunk: vertebrae, jaws, four limbs, amniotic egg, hair. The node shared by lizard and mouse lights up as their most recent common ancestor, more recent than the one either shares with frog. Finally lizard and mouse swap places by rotating about their node, and the relationships stay the same.",
    "tags": ["phylogenetic tree", "cladogram", "shared derived characters", "most recent common ancestor", "node", "outgroup", "clade", "relatedness", "rotating branches", "evolutionary relationships"],
    "aliases": ["how to read a phylogenetic tree", "which two organisms are most closely related", "what does a node on a cladogram mean"],
    "example": "lancelet, lamprey, tuna, frog, lizard, mouse with vertebrae, jaws, four limbs, amniotic egg, hair",
}

TAXA = ["lancelet", "lamprey", "tuna", "frog", "lizard", "mouse"]
TRAITS = ["vertebrae", "jaws", "four limbs", "amniotic egg", "hair"]


class BioPhylogeneticTree(BoardScene):
    def construct(self):
        self.title("Reading a cladogram")
        R, M = np.array([-5.4, -2.2, 0]), np.array([3.0, 2.0, 0])
        xs = [-5.0, -3.4, -1.8, -0.2, 1.4, 3.0]
        d = M - R
        def node(x):
            # branch from leaf (x, 2) going down-right meets the trunk R + t d
            t = (x + 2.0 - R[0] - R[1]) / (d[0] + d[1])
            return R + t * d
        nodes = [node(x) for x in xs[:-1]]
        trunk = Line(R, M, color=CHALK, stroke_width=4)
        branches = VGroup(*[Line(nodes[i], [xs[i], 2.0, 0], color=CHALK, stroke_width=4) for i in range(5)])
        labels = VGroup(*[T(n, 24, C1 if i else GREY_A).move_to([xs[i], 2.3, 0]) for i, n in enumerate(TAXA)])
        self.play(Create(trunk), run_time=1.0)
        self.play(LaggedStart(*[Create(b) for b in branches], lag_ratio=0.15), LaggedStart(*[Write(l) for l in labels], lag_ratio=0.15), run_time=1.6)
        self.caption("Each node is a common ancestor.", wait=0.6)

        u = d / np.linalg.norm(d)
        perp = np.array([u[1], -u[0], 0])
        ticks, tl = VGroup(), VGroup()
        ends = nodes + [M]
        for i, name in enumerate(TRAITS):
            mid = (ends[i] + ends[i + 1]) / 2
            ticks.add(Line(mid - perp * 0.18, mid + perp * 0.18, color=HI, stroke_width=6))
            tl.add(T(name, 24, HI).next_to(mid + perp * 0.2, RIGHT, buff=0.1).shift(DOWN * 0.1))
        for i in range(5):
            self.play(Create(ticks[i]), Write(tl[i]), run_time=0.5)
        self.caption("Ticks mark new traits shared by everything above.", wait=0.8)
        self.play(Indicate(labels[0], color=GREY_A))
        self.caption("Lancelet is the outgroup: it has none of them.", wait=0.6)

        mrca = Dot(nodes[4], radius=0.14, color=C3)
        clade = VGroup(Line(nodes[4], [xs[4], 2.0, 0]), Line(nodes[4], M)).set_color(C3).set_stroke(width=7)
        self.play(FadeIn(mrca, scale=2), Create(clade), labels[4].animate.set_color(C3), labels[5].animate.set_color(C3))
        self.caption("Lizard and mouse share the most recent ancestor.", wait=1.0)
        a, b = labels[4], labels[5]
        pa, pb = a.get_center(), b.get_center()
        self.play(a.animate.move_to(pb), b.animate.move_to(pa), run_time=1.2)
        self.caption("Swapping branches at a node changes nothing.", wait=1.2)
        self.ending("Which node joins the two groups in your problem?")
