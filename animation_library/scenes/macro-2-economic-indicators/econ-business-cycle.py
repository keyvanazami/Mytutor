import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-business-cycle",
    "title": "The business cycle: peak, recession, trough, expansion and output gaps",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 2: Economic Indicators and the Business Cycle",
    "ced_topics": ["2.7"],
    "concept": "Real GDP fluctuates around its rising long-run trend (potential output): it falls from a peak through a recession to a trough and then expands; when actual output is below potential there is a negative (recessionary) output gap with cyclical unemployment, and above potential a positive (inflationary) gap",
    "description": "A dashed upward trend line for potential real GDP is drawn, then actual real GDP waves around it as a dot travels along the curve; labels pop up at the peak, the recession, the trough and the expansion; the areas below the trend are shaded as recessionary gaps (unemployment above the natural rate) and those above as inflationary gaps.",
    "tags": ["business cycle", "peak", "trough", "recession", "expansion", "contraction", "potential GDP", "output gap", "recessionary gap", "inflationary gap"],
    "aliases": ["what are the phases of the business cycle", "what is an output gap", "recessionary vs inflationary gap"],
    "example": "real GDP waving around a rising potential-output trend line",
}


class EconBusinessCycle(BoardScene):
    def construct(self):
        self.title("The business cycle")
        ax, labs = econ_axes("Time", "Real GDP", x_len=9.0, y_len=4.6)
        VGroup(ax, labs).move_to([-0.8, -0.1, 0])
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        trend = lambda x: 2 + 0.6 * x
        f = lambda x: trend(x) + 1.3 * np.sin(1.25 * (x - 0.6))
        tl = DashedLine(ax.c2p(0.3, trend(0.3)), ax.c2p(9.5, trend(9.5)), color=GREY_A, stroke_width=3)
        tll = T("potential (trend)", 22, GREY_A).next_to(ax.c2p(9.5, trend(9.5)), RIGHT, buff=0.1)
        self.play(Create(tl), FadeIn(tll))
        self.caption("Over time the economy can produce more and more.", wait=0.8)
        curve = ax.plot(f, x_range=[0.3, 9.5], color=C1, stroke_width=5)
        dot = Dot(ax.c2p(0.3, f(0.3)), color=HI, radius=0.1)
        self.add(dot)
        self.play(Create(curve), MoveAlongPath(dot, curve), run_time=3, rate_func=linear)
        self.caption("Actual real GDP rises and falls around that trend.", color=C1, wait=0.6)
        xp = 0.6 + PI / 2 / 1.25
        xt = xp + PI / 1.25
        marks = [(xp, "peak", UP), ((xp + xt) / 2, "recession", DL), (xt, "trough", DOWN), (xt + 1.25, "expansion", UL)]
        labsg = VGroup()
        for x, name, d in marks:
            p = ax.c2p(x, f(x))
            labsg.add(VGroup(Dot(p, color=HI, radius=0.08), T(name, SMALL, HI).next_to(p, d, buff=0.15)))
        self.play(LaggedStart(*[FadeIn(m, scale=1.5) for m in labsg], lag_ratio=0.4), run_time=2)
        self.caption("Peak, recession, trough, expansion, then repeat.", color=HI, wait=1.0)
        xs_low = np.linspace(xp + PI / 2.5, xt + PI / 2.5, 40)
        low = Polygon(*[ax.c2p(x, f(x)) for x in xs_low] + [ax.c2p(x, trend(x)) for x in xs_low[::-1]],
                      stroke_width=0, fill_color=C4, fill_opacity=0.55)
        xs_hi = np.linspace(0.6, 0.6 + PI / 1.25, 40)
        high = Polygon(*[ax.c2p(x, f(x)) for x in xs_hi] + [ax.c2p(x, trend(x)) for x in xs_hi[::-1]],
                       stroke_width=0, fill_color=C3, fill_opacity=0.55)
        self.play(FadeOut(labsg), FadeIn(low))
        self.caption("Below trend: recessionary gap, cyclical unemployment.", color=C4, wait=1.3)
        self.play(FadeIn(high))
        self.caption("Above trend: inflationary gap, prices speed up.", color=C3, wait=1.4)
        self.ending("Is the economy in your problem above or below potential?")
