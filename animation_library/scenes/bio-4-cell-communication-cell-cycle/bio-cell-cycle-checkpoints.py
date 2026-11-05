import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-cell-cycle-checkpoints",
    "title": "The cell cycle, mitosis and checkpoints",
    "courses": ["AP Biology"],
    "unit": "Bio 4: Cell Communication and Cell Cycle",
    "ced_topics": ["4.5", "4.6"],
    "concept": "In interphase a cell grows (G1), replicates its DNA (S) and prepares (G2); in mitosis replicated chromosomes line up at the metaphase plate and sister chromatids separate so each daughter cell gets an identical set; checkpoints at G1, G2 and M stop the cycle until conditions are right",
    "description": "A cycle wheel with G1, S, G2 and M sectors and red checkpoint bars; a marker travels round it while a cell with 2n = 4 chromosomes changes beside it: in S each chromosome gains a sister chromatid, at metaphase all four line up on the middle of the cell with spindle fibres, in anaphase the sisters are pulled to opposite poles, and cytokinesis gives two daughter cells with four chromosomes each. The marker pauses at the G1, G2 and M checkpoints.",
    "tags": ["cell cycle", "mitosis phases", "interphase G1 S G2", "cell cycle checkpoints", "metaphase plate", "anaphase sister chromatids separate", "cytokinesis", "spindle checkpoint", "cyclins and CDKs", "identical daughter cells"],
    "aliases": ["what happens in each phase of mitosis", "what do cell cycle checkpoints check", "when is DNA replicated in the cell cycle"],
    "example": "a cell with 2n = 4 going through G1, S, G2 and mitosis",
}

FR = [("G1", 0.40, C1), ("S", 0.30, C2), ("G2", 0.18, C4), ("M", 0.12, C3)]


class BioCellCycleCheckpoints(BoardScene):
    def construct(self):
        self.title("The cell cycle and checkpoints")
        W = np.array([-3.7, -0.1, 0])
        wheel, cum = VGroup(), 0.0
        for name, f, col in FR:
            sec = AnnularSector(inner_radius=1.05, outer_radius=2.05, angle=f * TAU,
                                start_angle=PI / 2 - (cum + f) * TAU, color=col, fill_opacity=0.45,
                                stroke_width=2, stroke_color=BOARD).shift(W)
            mid = PI / 2 - (cum + f * (0.35 if name == "M" else 0.5)) * TAU
            lab = T(name, MID if name != "M" else SMALL).move_to(W + 1.55 * np.array([np.cos(mid), np.sin(mid), 0]))
            wheel.add(sec, lab)
            cum += f
        cps = {}
        for key, c in (("G1", 0.40), ("G2", 0.88), ("M", 0.975)):
            a = PI / 2 - c * TAU
            u = np.array([np.cos(a), np.sin(a), 0])
            cps[key] = Line(W + u * 0.95, W + u * 2.15, color=RED, stroke_width=9)
        inter = T("interphase", 24, GREY_A).move_to(W + np.array([0, 0, 0]))
        p = ValueTracker(0.02)
        mark = always_redraw(lambda: Dot(W + 2.35 * np.array([np.cos(PI / 2 - p.get_value() * TAU),
                                                                np.sin(PI / 2 - p.get_value() * TAU), 0]),
                                         radius=0.13, color=HI))
        self.play(FadeIn(wheel), Write(inter), run_time=1.0)
        self.play(*[Create(c) for c in cps.values()], FadeIn(mark), run_time=0.6)

        C = np.array([3.7, 0.0, 0])
        cell = Circle(radius=1.75, color=GREY_A, stroke_width=3).set_fill(GREY_E, 0.3).move_to(C)
        L = [0.75, 0.75, 0.45, 0.45]
        cols = [C1, BLUE_D, C3, "#c8641e"]
        g1pos = [(-0.75, 0.55, 0.4), (0.45, 0.75, -0.5), (-0.35, -0.75, 0.9), (0.75, -0.35, -0.25)]

        def chromatid(i):
            return RoundedRectangle(width=0.17, height=L[i], corner_radius=0.08, stroke_width=0).set_fill(cols[i], 1)

        A = VGroup()
        for i, (dx, dy, r) in enumerate(g1pos):
            A.add(chromatid(i).rotate(r).move_to(C + np.array([dx, dy, 0])))
        self.play(FadeIn(cell), FadeIn(A))
        self.play(p.animate.set_value(0.38), run_time=1.2)
        self.caption("G1: the cell grows and does its normal work.", wait=0.4)
        self.play(Indicate(cps["G1"], color=RED, scale_factor=1.3))
        self.caption("G1 checkpoint: is the cell ready to copy its DNA?", wait=0.6)

        B = VGroup()
        for i, (dx, dy, r) in enumerate(g1pos):
            perp = np.array([np.cos(r), np.sin(r), 0]) * 0.17
            B.add(A[i].copy().shift(perp))
        self.play(p.animate.set_value(0.68), *[TransformFromCopy(A[i], B[i]) for i in range(4)], run_time=1.4)
        self.caption("S phase: DNA replicates, making sister chromatids.", wait=0.6)
        self.play(p.animate.set_value(0.86), run_time=0.8)
        self.play(Indicate(cps["G2"], color=RED, scale_factor=1.3))
        self.caption("G2 checkpoint: was the DNA copied without damage?", wait=0.6)

        ys = [0.95, 0.05, -0.65, -1.2]
        tA = VGroup(*[chromatid(i).move_to(C + np.array([-0.09, ys[i], 0])) for i in range(4)])
        tB = VGroup(*[chromatid(i).move_to(C + np.array([0.09, ys[i], 0])) for i in range(4)])
        spin = VGroup(*[Line(C + s * RIGHT * 1.55, C + np.array([s * 0.18, ys[i], 0]), color=GREY_B, stroke_width=1.5)
                        for i in range(4) for s in (-1, 1)])
        self.play(p.animate.set_value(0.92), Transform(A, tA), Transform(B, tB), run_time=1.2)
        self.play(Create(spin), run_time=0.6)
        self.play(Indicate(cps["M"], color=RED, scale_factor=1.3))
        self.caption("Metaphase: all line up; M checkpoint checks spindles.", wait=0.6)

        self.play(p.animate.set_value(0.988),
                  *[A[i].animate.move_to(C + np.array([-1.05, ys[i] * 0.85, 0])) for i in range(4)],
                  *[B[i].animate.move_to(C + np.array([1.05, ys[i] * 0.85, 0])) for i in range(4)],
                  FadeOut(spin), run_time=1.2)
        self.caption("Anaphase: sister chromatids are pulled apart.", wait=0.5)
        left, right = C + LEFT * 1.0, C + RIGHT * 1.0
        c1 = Circle(radius=0.98, color=GREY_A, stroke_width=3).set_fill(GREY_E, 0.3).move_to(left)
        c2 = c1.copy().move_to(right)
        self.play(p.animate.set_value(1.0), ReplacementTransform(cell, VGroup(c1, c2)),
                  A.animate.scale(0.62).move_to(left), B.animate.scale(0.62).move_to(right), run_time=1.2)
        self.caption("Cytokinesis: two identical cells, 4 chromosomes each.", wait=1.2)
        self.ending("Which phase or checkpoint is your problem about?")
