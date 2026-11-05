import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-relocation-vs-expansion-diffusion",
    "title": "Relocation diffusion vs expansion diffusion",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 3: Cultural Patterns and Processes",
    "ced_topics": ["3.4"],
    "concept": "In relocation diffusion people carry a cultural trait with them when they migrate, so it appears in a new, distant place; in expansion diffusion the trait spreads outward from its hearth through the population while staying strong at the hearth",
    "description": "Two grids of dots sit side by side, each with a hearth. On the left (relocation), a group of coloured dots physically travels from the hearth across the board and the trait appears in a far-away cluster, with a gap between (e.g. a language carried by migrants). On the right (expansion), the colour spreads ring by ring from the hearth to neighbouring dots while the hearth stays coloured (e.g. a slang word or a fast-food chain spreading).",
    "tags": ["relocation diffusion", "expansion diffusion", "cultural diffusion", "hearth", "contagious diffusion", "hierarchical diffusion", "stimulus diffusion", "migration and culture", "spread of religion", "spread of language"],
    "aliases": ["difference between relocation and expansion diffusion", "how do cultural traits spread", "is this relocation or expansion diffusion"],
    "example": "relocation: migrants carry a language to a distant city; expansion: a trend spreads outward from its hearth",
}


class HugeoRelocationVsExpansionDiffusion(BoardScene):
    def construct(self):
        self.title("Relocation vs expansion diffusion")
        n, gap = 7, 0.62

        def grid(cx):
            g = VGroup()
            for r in range(n):
                for c in range(n):
                    g.add(Dot([cx + (c - 3) * gap, -0.2 + (3 - r) * gap, 0], radius=0.11, color=GREY_B))
            return g
        L, R = grid(-3.4), grid(3.4)
        divider = DashedLine([0, 2.5, 0], [0, -2.6, 0], color=GREY_D)
        lt = T("relocation", MID, C3).move_to([-3.4, 2.55, 0])
        rt = T("expansion", MID, C2).move_to([3.4, 2.55, 0])
        self.play(FadeIn(L), FadeIn(R), Create(divider), FadeIn(lt), FadeIn(rt), run_time=1)
        hl = [n * 5 + 1, n * 5 + 2, n * 6 + 1, n * 6 + 2]
        hearth_l = SurroundingRectangle(VGroup(*[L[i] for i in hl]), color=C3, buff=0.12)
        hr = n * 3 + 3
        hearth_r = Circle(radius=0.3, color=C2).move_to(R[hr])
        hlab = T("hearth", 22, C3).next_to(hearth_l, DOWN, buff=0.08)
        hlab2 = T("hearth", 22, C2).next_to(hearth_r, DOWN, buff=0.02).shift(DOWN * 0.05)
        self.play(*[L[i].animate.set_color(C3) for i in hl], R[hr].animate.set_color(C2),
                  Create(hearth_l), Create(hearth_r), FadeIn(hlab), run_time=0.8)
        self.caption("Each trait starts at a hearth.", wait=0.6)

        movers = VGroup(*[L[i].copy() for i in hl[:3]])
        targets = [n * 1 + 5, n * 0 + 5, n * 1 + 6]
        self.play(*[m.animate.move_to(L[t]).scale(1.3) for m, t in zip(movers, targets)], run_time=1.6)
        self.play(*[L[t].animate.set_color(C3) for t in targets], FadeOut(movers), run_time=0.4)
        self.caption("Relocation: people carry it to a new place.", color=C3, wait=1.0)
        self.caption("The places in between never get it.", color=C3, wait=0.8)

        for ring in (1, 2, 3):
            idx = [r * n + c for r in range(n) for c in range(n) if max(abs(r - 3), abs(c - 3)) == ring]
            self.play(*[R[i].animate.set_color(C2) for i in idx], run_time=0.6)
            self.wait(0.2)
        self.caption("Expansion: it spreads outward from the hearth.", color=C2, wait=0.8)
        self.play(Indicate(R[hr], color=HI, scale_factor=1.8))
        self.caption("And it stays strong back at the hearth.", color=C2, wait=1.0)
        self.ending("Did people move, or did the idea spread, in yours?")
