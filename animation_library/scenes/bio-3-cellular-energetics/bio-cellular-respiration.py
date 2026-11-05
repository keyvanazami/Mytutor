import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-cellular-respiration",
    "title": "Cellular respiration: where the ATP comes from",
    "courses": ["AP Biology"],
    "unit": "Bio 3: Cellular Energetics",
    "ced_topics": ["3.5"],
    "concept": "Glycolysis, pyruvate oxidation and the Krebs cycle make only a few ATP directly; most of glucose's energy is carried as electrons by NADH and FADH₂ to the electron transport chain, which pumps H⁺ to build a gradient that ATP synthase uses (chemiosmosis), with O₂ as the final electron acceptor",
    "description": "Four stages in a row: glycolysis (cytosol), pyruvate oxidation, Krebs cycle, electron transport chain + chemiosmosis. Under each the products per glucose appear (2 ATP + 2 NADH; 2 NADH + 2 CO₂; 2 ATP + 6 NADH + 2 FADH₂ + 4 CO₂; about 26-28 ATP), an ATP tally bar grows a little for each early stage, electron-carrier dots stream from the first three stages into the ETC, and the tally then jumps to about 30-32 ATP while O₂ + electrons → H₂O appears.",
    "tags": ["cellular respiration", "glycolysis", "Krebs cycle", "citric acid cycle", "pyruvate oxidation", "electron transport chain", "oxidative phosphorylation", "chemiosmosis", "NADH and FADH2", "ATP yield"],
    "aliases": ["where is most ATP made in respiration", "what do NADH and FADH2 do", "why is oxygen needed for cellular respiration"],
    "example": "1 glucose: 2 + 2 + about 26-28 ≈ 30-32 ATP",
}


class BioCellularRespiration(BoardScene):
    def construct(self):
        self.title("Cellular respiration: the ATP tally")
        grp, boxes, arrows = flow("glycolysis\n(cytosol)", "pyruvate\noxidation", "Krebs\ncycle",
                                  "electron transport\n+ chemiosmosis", size=26, buff=0.55,
                                  colors=[C2, C1, C1, C4], max_width=12.8)
        grp.move_to([0, 1.75, 0])
        mito = T("in the mitochondrion →", 22, GREY_A).next_to(boxes[1], UP, buff=0.15).align_to(boxes[1], LEFT)
        self.play(LaggedStart(*[FadeIn(b) for b in boxes], lag_ratio=0.2), run_time=1.2)
        self.play(*[GrowArrow(a) for a in arrows], Write(mito))

        outs = ["2 ATP\n2 NADH", "2 NADH\n2 CO₂", "2 ATP, 6 NADH\n2 FADH₂, 4 CO₂", "≈ 26–28 ATP"]
        labs = VGroup()
        for b, o in zip(boxes, outs):
            l = VGroup(*[T(s, 24, CHALK) for s in o.split("\n")]).arrange(DOWN, buff=0.06)
            l.next_to(b, DOWN, buff=0.25)
            labs.add(l)

        unit = 12.0 / 32
        x0 = -6.0
        frame = Rectangle(width=12.0, height=0.45, color=GREY_B, stroke_width=2).move_to([0, -2.25, 0])
        tally = T("ATP so far: 0", MID, HI).move_to([-3.6, -1.6, 0])
        self.play(Create(frame), Write(tally))
        segs = VGroup()
        state = {"n": 0}

        def add_atp(n, color):
            seg = Rectangle(width=n * unit, height=0.45, stroke_width=0).set_fill(color, 0.8)
            seg.move_to([x0 + (state["n"] + n / 2) * unit, -2.25, 0])
            state["n"] += n
            new = T(f"ATP so far: {state['n']}" if state["n"] < 30 else "ATP ≈ 30–32", MID, HI).move_to(tally)
            return seg, new

        self.play(Write(labs[0]), Indicate(boxes[0], color=C2))
        seg, new = add_atp(2, C2)
        self.play(GrowFromEdge(seg, LEFT), Transform(tally, new))
        segs.add(seg)
        self.caption("Glycolysis: glucose → 2 pyruvate, net 2 ATP.", wait=0.8)
        self.play(Write(labs[1]), Indicate(boxes[1], color=C1))
        self.play(Write(labs[2]), Indicate(boxes[2], color=C1))
        seg, new = add_atp(2, C1)
        self.play(GrowFromEdge(seg, LEFT), Transform(tally, new))
        self.caption("Then the carbons leave as CO₂: only 4 ATP so far.", wait=1.0)

        dots = VGroup()
        for i, k in ((0, 2), (1, 2), (2, 4)):
            for j in range(k):
                dots.add(Dot(labs[i].get_bottom() + DOWN * 0.25 + RIGHT * (j - (k - 1) / 2) * 0.3, radius=0.09, color=C3))
        self.play(FadeIn(dots))
        target = labs[3].get_bottom() + DOWN * 0.35
        self.play(LaggedStart(*[d.animate.move_to(target + RIGHT * (i % 4 - 1.5) * 0.25) for i, d in enumerate(dots)],
                              lag_ratio=0.08), run_time=1.6)
        self.caption("Most energy rides on NADH and FADH₂ electrons.", wait=1.0)
        self.play(FadeOut(dots, scale=0.3), Write(labs[3]), Indicate(boxes[3], color=C4))
        seg, new = add_atp(28, C4)
        self.play(GrowFromEdge(seg, LEFT), Transform(tally, new), run_time=1.5)
        self.caption("The ETC pumps H⁺; ATP synthase makes most ATP.", wait=1.2)
        o2 = T("O₂ + e⁻ + H⁺ → H₂O", SMALL, C1).move_to([3.4, -1.6, 0])
        self.play(Write(o2))
        self.caption("O₂ is the final electron acceptor: it becomes H₂O.", wait=1.4)
        self.ending("Which stage makes the molecule in your problem?")
