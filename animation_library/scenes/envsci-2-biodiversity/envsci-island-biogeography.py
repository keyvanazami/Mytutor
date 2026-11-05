import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-island-biogeography",
    "title": "Island biogeography: island size and distance",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 2: The Living World: Biodiversity",
    "ced_topics": ["2.3"],
    "concept": "The number of species on an island settles where the immigration rate (higher for islands near the mainland) equals the extinction rate (higher for small islands), so large, near islands hold the most species",
    "description": "Species dots fly from a mainland to a large near island and a small far island; more land on the near one. Then a graph of rate against number of species draws a falling immigration curve and a rising extinction curve that cross at 5 species for the large island; a steeper extinction curve for a small island crosses at fewer species.",
    "tags": ["island biogeography", "MacArthur and Wilson", "immigration rate", "extinction rate", "species richness", "island size", "distance from mainland", "habitat fragmentation", "equilibrium number of species", "habitat islands"],
    "aliases": ["why do bigger islands have more species", "how does distance from the mainland affect species", "what is the theory of island biogeography"],
    "example": "large near island: equilibrium 5 species; small island: about 3",
}


class EnvsciIslandBiogeography(BoardScene):
    def construct(self):
        self.title("Island biogeography")
        main = Rectangle(width=0.9, height=4.6, stroke_color=C2, fill_color=C2, fill_opacity=0.5).move_to([-6.25, 0.1, 0])
        main_l = T("mainland", 22, C2).rotate(PI / 2).move_to([-6.25, 0.1, 0])
        big = Ellipse(width=2.0, height=1.4, color=C2, fill_opacity=0.35).move_to([-4.1, 1.2, 0])
        small = Ellipse(width=0.9, height=0.6, color=C2, fill_opacity=0.35).move_to([-1.6, -1.3, 0])
        big_l = T("large, near", 24, CHALK).next_to(big, UP, buff=0.1)
        small_l = T("small, far", 24, CHALK).next_to(small, DOWN, buff=0.12)
        self.play(FadeIn(main), FadeIn(main_l), FadeIn(big), FadeIn(small), FadeIn(big_l), FadeIn(small_l), run_time=1)
        self.caption("Species from the mainland colonize islands.", wait=0.3)

        rng = np.random.default_rng(3)
        moves = []
        for k in range(7):
            d = Dot([-5.8, 1.2 + rng.uniform(-1.2, 0.8), 0], radius=0.08, color=HI)
            tgt = big.get_center() + np.array([rng.uniform(-0.6, 0.6), rng.uniform(-0.35, 0.35), 0])
            moves.append((d, tgt))
        for k in range(2):
            d = Dot([-5.8, -1.0 + 0.3 * k, 0], radius=0.08, color=HI)
            tgt = small.get_center() + np.array([0.2 * (k - 0.5), 0, 0])
            moves.append((d, tgt))
        dots = VGroup(*[d for d, _ in moves])
        self.play(FadeIn(dots), run_time=0.3)
        self.play(*[d.animate.move_to(t) for d, t in moves], run_time=2)
        self.caption("Near and large: more arrive, fewer die out.", color=HI, wait=0.6)

        ax, ex = board_axes((0, 10, 2), (0, 8, 2), x_len=5.4, y_len=4.0, x_label="species", y_label="rate", size=20)
        VGroup(ax, ex).move_to([3.3, 0.0, 0])
        self.play(Create(ax), FadeIn(ex), run_time=0.8)
        imm = lambda s: 8 * (1 - s / 10) ** 1.6
        ext = lambda s: 8 * (s / 10) ** 1.6
        ext_small = lambda s: min(8.0, 8 * (s / 5) ** 1.6)
        ci = ax.plot(imm, x_range=[0, 10], color=C1, stroke_width=4)
        ce = ax.plot(ext, x_range=[0, 10], color=C3, stroke_width=4)
        li = T("immigration", 22, C1).next_to(ax.c2p(1.3, 6.6), RIGHT, buff=0.1)
        le = T("extinction", 22, C3).next_to(ax.c2p(10, 8), LEFT, buff=0.15).shift(DOWN * 0.1)
        self.play(Create(ci), FadeIn(li), run_time=1)
        self.caption("Immigration falls as the island fills up.", color=C1, wait=0.4)
        self.play(Create(ce), FadeIn(le), run_time=1)
        self.caption("Extinction rises with more species to lose.", color=C3, wait=0.4)
        eq = Dot(ax.c2p(5, imm(5)), color=HI, radius=0.1)
        guide = DashedLine(ax.c2p(5, imm(5)), ax.c2p(5, 0), color=HI, stroke_width=2)
        self.play(FadeIn(eq), Create(guide), Indicate(dots[:7], color=HI), run_time=0.8)
        self.caption("Where they cross: about 5 species stay.", color=HI, wait=0.6)

        # equilibrium for the small island: solve imm(s) = ext_small(s)
        lo, hi = 0.0, 5.0
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if imm(mid) > ext_small(mid) else (lo, mid)
        s2 = (lo + hi) / 2
        cs = ax.plot(ext_small, x_range=[0, 5], color=C4, stroke_width=4)
        ls = T("small island", 22, C4).next_to(ax.c2p(5, 8), LEFT, buff=0.15).shift(DOWN * 0.1)
        eq2 = Dot(ax.c2p(s2, imm(s2)), color=C4, radius=0.1)
        g2 = DashedLine(ax.c2p(s2, imm(s2)), ax.c2p(s2, 0), color=C4, stroke_width=2)
        self.play(Create(cs), FadeIn(ls), run_time=1)
        self.play(FadeIn(eq2), Create(g2), Indicate(dots[7:], color=C4), run_time=0.8)
        self.caption("Small island: extinction higher, about 3 species.", color=C4, wait=1.6)
        self.ending("Is your island (or habitat patch) big or small, near or far?")
