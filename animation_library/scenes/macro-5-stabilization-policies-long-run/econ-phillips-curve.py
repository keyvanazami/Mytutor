import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-phillips-curve",
    "title": "Short-run and long-run Phillips curves",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 5: Long-Run Consequences of Stabilization Policies",
    "ced_topics": ["5.1", "5.2"],
    "concept": "The short-run Phillips curve shows a trade-off between inflation and unemployment, and a change in aggregate demand is a movement along it; once people expect the higher inflation, the SRPC shifts up and unemployment returns to the natural rate, so the long-run Phillips curve is vertical at the natural rate of unemployment",
    "description": "The SRPC slopes down through (5%, 3%) and the vertical LRPC stands at the 5% natural rate; AD increases and the point moves up along the SRPC to 3% unemployment and 5% inflation; expected inflation rises, the SRPC shifts up by 2 points and the point moves right to the LRPC at 5% unemployment and 5% inflation; there is no lasting trade-off.",
    "tags": ["Phillips curve", "short-run Phillips curve", "long-run Phillips curve", "SRPC", "LRPC", "natural rate of unemployment", "inflation unemployment trade-off", "expected inflation", "movement along SRPC", "shift of SRPC"],
    "aliases": ["why is the long-run Phillips curve vertical", "what shifts the short-run Phillips curve", "AD increase on the Phillips curve"],
    "example": "start (5%, 3%); AD up → (3%, 5%); expectations adjust → (5%, 5%)",
}


class EconPhillipsCurve(BoardScene):
    def construct(self):
        self.title("The Phillips curve")
        ax, labs = econ_axes("Unemployment rate", "Inflation rate")
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        labs[1].shift(RIGHT * (ax.get_left()[0] - 0.3 - labs[1].get_left()[0]))
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        lr = line_on(ax, (5, 0.3), (5, 9.6), GREY_A, "LRPC")
        sr = line_on(ax, (1, 7), (7.3, 0.7), C1, "SRPC₁")
        self.play(Create(lr), Create(sr))
        un = T("5%", 22, GREY_A).next_to(ax.c2p(5, 0), DOWN, buff=0.1)
        d = Dot(ax.c2p(5, 3), color=HI, radius=0.11)
        g = dashed_to_axes(ax, 5, 3)
        i3 = T("3%", 22, HI).next_to(ax.c2p(0, 3), LEFT, buff=0.1)
        self.play(FadeIn(un), FadeIn(d), FadeIn(g), FadeIn(i3))
        self.caption("LRPC: vertical at the natural rate of unemployment.", wait=1.0)
        p = side_panel(T("AD ↑ (short run):", SMALL, C1), T("unemployment 5% → 3%", SMALL), T("inflation 3% → 5%", SMALL),
                       T("expected inflation ↑:", SMALL, C2), T("SRPC shifts up", SMALL, C2), T("back to 5% unemployment", SMALL),
                       center_x=4.1, width=5.0)
        self.play(Write(p[0]))
        g2 = dashed_to_axes(ax, 3, 5)
        i5 = T("5%", 22, HI).next_to(ax.c2p(0, 5), LEFT, buff=0.1)
        self.play(d.animate.move_to(ax.c2p(3, 5)), FadeOut(g), run_time=1.5)
        self.play(FadeIn(g2), FadeIn(i5), Write(p[1:3]))
        self.caption("AD rises: move up along the SRPC.", color=C1, wait=1.2)
        sr2 = line_on(ax, (1, 9), (8, 2), C2, "SRPC₂")
        self.add(sr.copy().set_opacity(0.3))
        self.play(Write(p[3]))
        self.play(ReplacementTransform(sr, sr2), run_time=1.5)
        self.play(Write(p[4]))
        self.caption("People expect more inflation: SRPC shifts up.", color=C2, wait=0.6)
        g3 = DashedLine(ax.c2p(5, 5), ax.c2p(0, 5), color=GREY_A, stroke_width=2)
        self.play(d.animate.move_to(ax.c2p(5, 5)), FadeOut(g2), FadeIn(g3), run_time=1.5)
        self.play(Write(p[5]))
        self.caption("Long run: same unemployment, higher inflation.", color=HI, wait=1.6)
        self.ending("Is your problem about a move along or a shift of the SRPC?")
