import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-selection-modes",
    "title": "Natural selection on a trait: directional, stabilizing, disruptive",
    "courses": ["AP Biology"],
    "unit": "Bio 7: Natural Selection",
    "ced_topics": ["7.1", "7.2"],
    "concept": "Natural selection acts on phenotypes: individuals whose heritable trait values suit the environment leave more offspring, so the trait distribution shifts toward one extreme (directional), narrows around the middle (stabilizing) or splits toward both extremes (disruptive)",
    "description": "A bell-shaped distribution of a heritable trait. Directional: in a drought the shallow-beaked finches (left tail, shaded red) leave fewer offspring and the next generation's curve slides right. Stabilizing: both tails (very small and very large babies) are shaded and the curve narrows and grows taller around the middle. Disruptive: the middle is shaded and the curve splits into two humps at the extremes. Each time the old curve stays as a dashed ghost.",
    "tags": ["natural selection", "directional selection", "stabilizing selection", "disruptive selection", "phenotypic variation", "trait distribution", "differential reproductive success", "fitness", "Galapagos finch beak depth", "evolution of populations"],
    "aliases": ["difference between directional stabilizing and disruptive selection", "how does natural selection change a population graph", "which type of selection is this"],
    "example": "finch beak depth in a drought (directional), human birth weight (stabilizing), seedcracker bill size (disruptive)",
}


def g(x, m, s):
    return np.exp(-((x - m) / s) ** 2 / 2) / (s * np.sqrt(2 * np.pi))


class BioSelectionModes(BoardScene):
    def construct(self):
        self.title("Three ways selection shapes a trait")
        ax, ex = board_axes((0, 10, 2), (0, 0.5, 0.1), x_len=8.6, y_len=3.7, numbers=False,
                            x_label="trait", y_label="number", size=22)
        VGroup(ax, ex).move_to([-0.6, -0.15, 0])
        base = lambda x: g(x, 5, 1.3)
        cur = ax.plot(base, x_range=[0, 10], color=C1, stroke_width=4)
        self.play(Create(ax), FadeIn(ex), Create(cur), run_time=1.2)
        self.caption("A trait varies; most individuals are near the middle.", wait=0.6)

        cases = [
            ("directional", "drought: deeper beaks survive", [(0, 4.0)], lambda x: g(x, 6.3, 1.2),
             "Directional: one extreme is favored; the curve shifts."),
            ("stabilizing", "birth weight: middle survives", [(0, 3.3), (6.7, 10)], lambda x: g(x, 5, 0.8),
             "Stabilizing: extremes lose; the curve narrows."),
            ("disruptive", "seed size: both extremes win", [(4.0, 6.0)],
             lambda x: 0.5 * g(x, 3.2, 0.9) + 0.5 * g(x, 6.8, 0.9),
             "Disruptive: the middle loses; the curve splits."),
        ]
        name = note = ghost = None
        for nm, nt, bad, newf, cap in cases:
            n1 = T(nm, MID, HI).move_to([4.7, 2.4, 0])
            n2 = T(nt, 24, GREY_A).next_to(n1, DOWN, buff=0.1)
            if n2.get_right()[0] > 6.7:
                n2.shift(LEFT * (n2.get_right()[0] - 6.7))
            fresh = ax.plot(base, x_range=[0, 10], color=C1, stroke_width=4)
            anims = [Write(n1), Write(n2)]
            if name is not None:
                anims += [FadeOut(name), FadeOut(note), FadeOut(ghost), ReplacementTransform(cur, fresh)]
                cur = fresh
            self.play(*anims, run_time=0.8)
            areas = VGroup(*[ax.get_area(cur, x_range=list(r), color=RED, opacity=0.55) for r in bad])
            self.play(FadeIn(areas))
            ghost = DashedVMobject(ax.plot(base, x_range=[0, 10], color=GREY_B, stroke_width=2), num_dashes=40)
            new = ax.plot(newf, x_range=[0, 10], color=C2, stroke_width=5)
            self.add(ghost)
            self.play(ReplacementTransform(cur, new), FadeOut(areas), run_time=1.4)
            cur = new
            name, note = n1, n2
            self.caption(cap, wait=1.0)
        self.ending("Which individuals leave more offspring in your problem?")
