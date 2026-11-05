import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-long-run-self-adjustment",
    "title": "Long-run self-adjustment: wages adjust and SRAS shifts back to LRAS",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 3: National Income and Price Determination",
    "ced_topics": ["3.7"],
    "concept": "Without policy, an output gap closes in the long run as nominal wages and other input prices adjust: in a recessionary gap high unemployment pushes wages down, SRAS shifts right and output returns to full employment at a lower price level; in an inflationary gap wages rise and SRAS shifts left",
    "description": "AD meets SRAS₁ at Y₁ = 4, left of LRAS at Yf = 6, with the price level at 6; high unemployment pushes nominal wages down, SRAS slides right step by step and the equilibrium moves down along AD until it reaches LRAS at Yf with the price level at 4; a panel notes that an inflationary gap self-corrects the other way.",
    "tags": ["long-run self-adjustment", "self-correction", "nominal wages", "sticky wages", "SRAS shifts right", "recessionary gap", "inflationary gap", "long-run equilibrium", "LRAS", "flexible wages and prices"],
    "aliases": ["how does the economy fix itself in the long run", "what happens to SRAS in a recession without policy", "long-run adjustment AD-AS"],
    "example": "AD: PL = 10 − Y; SRAS₁ through (4, 6) → SRAS₂ through (6, 4); LRAS at 6",
}


class EconLongRunSelfAdjustment(BoardScene):
    def construct(self):
        self.title("Long-run self-adjustment")
        ax, labs = econ_axes("Real GDP", "Price level")
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        lras = line_on(ax, (6, 0.3), (6, 9.6), GREY_A, "LRAS")
        ad = line_on(ax, (1, 9), (9.3, 0.7), C1, "AD")
        s = ValueTracker(0.0)
        sras = always_redraw(lambda: line_on(ax, (0.5 + s.get_value(), 2.5), (5.5 + s.get_value(), 7.5), C2, "SRAS"))
        self.play(Create(lras), Create(ad), Create(sras))
        dot = always_redraw(lambda: Dot(ax.c2p(4 + s.get_value() / 2, 6 - s.get_value() / 2), color=HI, radius=0.1))
        gd = always_redraw(lambda: dashed_to_axes(ax, 4 + s.get_value() / 2, 6 - s.get_value() / 2))
        yf = T("Yf", 22, GREY_A).next_to(ax.c2p(6, 0), DOWN, buff=0.1)
        self.play(FadeIn(dot), FadeIn(gd), FadeIn(yf))
        self.caption("A recession: output below Yf, high unemployment.", color=C4, wait=1.2)
        p = side_panel(T("unemployment high", SMALL), T("→ nominal wages fall", SMALL, C2), T("→ SRAS shifts right", SMALL, C2),
                       T("→ PL ↓, real GDP ↑ to Yf", SMALL, HI), center_x=4.1, width=5.0)
        self.play(Write(p[0]))
        self.play(Write(p[1]))
        self.caption("Workers accept lower wages; costs fall.", color=C2, wait=0.6)
        ghost = line_on(ax, (0.5, 2.5), (5.5, 7.5), C2, "SRAS₁").set_opacity(0.3)
        self.add(ghost)
        self.play(Write(p[2]))
        self.play(s.animate.set_value(4), run_time=3.5)
        self.play(Write(p[3]))
        self.caption("SRAS shifts right until output is back at Yf.", color=HI, wait=1.2)
        sras.clear_updaters()
        p2 = side_panel(T("Inflationary gap: the reverse", SMALL, C3), T("wages rise → SRAS shifts left", SMALL, C3),
                        center_x=4.1, width=5.0, top=-0.6)
        self.play(Write(p2))
        self.caption("In the long run, the economy returns to LRAS.", wait=1.6)
        self.ending("Which way will wages push SRAS in your problem?")
