import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-membrane-transport",
    "title": "Membrane transport: diffusion, facilitated diffusion, active transport",
    "courses": ["AP Biology"],
    "unit": "Bio 2: Cells",
    "ced_topics": ["2.4", "2.5", "2.6", "2.8"],
    "concept": "Small nonpolar molecules diffuse straight through the phospholipid bilayer and ions or polar molecules use channel or carrier proteins (facilitated diffusion), both passively down their concentration gradient; active transport pumps use ATP to move substances against their gradient",
    "description": "A phospholipid bilayer with crowded particles outside and few inside. O₂ molecules slip straight through the bilayer from high to low (simple diffusion). Na⁺ ions pass only through a channel protein, still high to low (facilitated diffusion). At the Na⁺/K⁺ pump an ATP becomes ADP + P and 3 Na⁺ are pushed out while 2 K⁺ are brought in, both against their gradients (active transport).",
    "tags": ["membrane transport", "simple diffusion", "facilitated diffusion", "channel protein", "active transport", "sodium potassium pump", "concentration gradient", "passive transport", "ATP", "selective permeability"],
    "aliases": ["difference between passive and active transport", "why do ions need a channel", "how does the sodium potassium pump work"],
    "example": "O₂ through the bilayer, Na⁺ through a channel, Na⁺/K⁺ pump: 3 Na⁺ out, 2 K⁺ in per ATP",
}


def bilayer(x0, x1, gaps):
    g = VGroup()
    x = x0
    while x <= x1:
        if not any(a <= x <= b for a, b in gaps):
            for s in (1, -1):
                g.add(Circle(0.12, color=GREY_B, stroke_width=2).set_fill(GREY_B, 0.8).move_to([x, 0.36 * s, 0]))
                g.add(Line([x - 0.04, 0.24 * s, 0], [x - 0.04, 0.04 * s, 0], color=GREY_C, stroke_width=2))
                g.add(Line([x + 0.04, 0.24 * s, 0], [x + 0.04, 0.04 * s, 0], color=GREY_C, stroke_width=2))
        x += 0.3
    return g


def spots(x0, x1, y0, y1, n, color, seed, r=0.1):
    rng = np.random.default_rng(seed)
    pts = []
    while len(pts) < n:
        p = np.array([rng.uniform(x0, x1), rng.uniform(y0, y1), 0])
        if all(np.linalg.norm(p - q) > 0.38 for q in pts):
            pts.append(p)
    return VGroup(*[Dot(p, radius=r, color=color) for p in pts])


class BioMembraneTransport(BoardScene):
    def construct(self):
        self.title("Moving across the membrane")
        mem = bilayer(-6.4, 6.4, [(-0.55, 0.55), (3.35, 4.65)])
        chan = VGroup(*[RoundedRectangle(width=0.32, height=1.3, corner_radius=0.1, color=C2, stroke_width=3)
                        .set_fill(C2, 0.5).move_to([x, 0, 0]) for x in (-0.34, 0.34)])
        pump = RoundedRectangle(width=1.2, height=1.4, corner_radius=0.3, color=C4, stroke_width=3).set_fill(C4, 0.4).move_to([4, 0, 0])
        out_l = T("outside", 24, GREY_A).move_to([-5.95, 1.0, 0])
        in_l = T("inside", 24, GREY_A).move_to([-5.95, -1.0, 0])
        self.play(LaggedStart(*[FadeIn(m) for m in mem], lag_ratio=0.003), FadeIn(chan), FadeIn(pump),
                  Write(out_l), Write(in_l), run_time=1.5)

        o_hi = spots(-5.0, -3.0, 0.8, 2.6, 9, C1, 1)
        o_lo = spots(-5.0, -3.0, -2.0, -0.8, 2, C1, 2)
        o_lab = T("O₂", SMALL, C1).move_to([-2.5, 2.5, 0])
        na_hi = spots(-1.3, 1.3, 0.8, 2.6, 9, C3, 3)
        na_lo = spots(-1.3, 1.3, -2.0, -0.8, 2, C3, 4)
        na_lab = T("Na⁺", SMALL, C3).move_to([1.75, 2.5, 0])
        self.play(FadeIn(o_hi), FadeIn(o_lo), Write(o_lab), FadeIn(na_hi), FadeIn(na_lo), Write(na_lab))

        # simple diffusion: straight through the bilayer
        movers = [o_hi[i] for i in (0, 1, 2)]
        targets = [[-4.6, -1.6, 0], [-3.6, -1.3, 0], [-4.1, -0.9, 0]]
        self.play(*[m.animate.move_to(t) for m, t in zip(movers, targets)], run_time=1.6)
        l1 = T("simple diffusion", SMALL, C1).move_to([-4.0, -2.45, 0])
        self.play(Write(l1))
        self.caption("Small nonpolar O₂ slips straight through the bilayer.", wait=1.0)

        # facilitated diffusion through the channel
        for i, t in zip((0, 1, 2), ([-0.7, -1.6, 0], [0.6, -1.4, 0], [0.0, -1.9, 0])):
            d = na_hi[i]
            path = VMobject().set_points_smoothly([d.get_center(), [0, 0.9, 0], [0, -0.9, 0], t])
            self.play(MoveAlongPath(d, path), run_time=0.7)
        l2 = T("facilitated diffusion", SMALL, C2).move_to([0, -2.45, 0])
        self.play(Write(l2))
        self.caption("Ions need a channel protein, still high → low.", wait=1.0)
        self.caption("Both are passive: down the gradient, no ATP.", wait=1.0)

        # active transport: Na+/K+ pump
        na_out = spots(2.9, 5.1, 1.35, 2.6, 7, C3, 5)
        k_out = VGroup(*[Dot([3.75 + 0.5 * i, 1.2, 0], radius=0.13, color=C4) for i in range(2)])
        k_in = spots(2.9, 5.1, -2.1, -1.35, 5, C4, 7, r=0.13)
        k_lab = T("K⁺", SMALL, C4).move_to([5.85, -1.75, 0])
        na_in = VGroup(*[Dot([3.6 + 0.4 * i, -0.95, 0], radius=0.1, color=C3) for i in range(3)])
        atp = T("ATP", SMALL, HI).move_to([5.7, -0.9, 0])
        self.play(FadeIn(na_out), FadeIn(k_in), FadeIn(na_in), FadeIn(k_out), Write(k_lab), Write(atp))
        adp = T("ADP + P", SMALL, HI).move_to([5.8, -0.9, 0])
        self.play(atp.animate.move_to(pump.get_center()).scale(0.8), run_time=0.6)
        self.play(ReplacementTransform(atp, adp), pump.animate.set_fill(HI, 0.4), run_time=0.6)
        self.play(*[d.animate.move_to([3.5 + 0.5 * i, 0.95, 0]) for i, d in enumerate(na_in)],
                  run_time=1.2)
        self.play(*[d.animate.move_to([3.75 + 0.5 * i, -0.95, 0]) for i, d in enumerate(k_out)],
                  pump.animate.set_fill(C4, 0.4), run_time=1.2)
        l3 = T("active transport", SMALL, C4).move_to([4.0, -2.45, 0])
        self.play(Write(l3))
        self.caption("A pump spends ATP to push ions against the gradient.", wait=1.2)
        self.caption("Na⁺/K⁺ pump: 3 Na⁺ out, 2 K⁺ in per ATP.", wait=1.4)
        self.ending("Is your substance moving down or against its gradient?")
