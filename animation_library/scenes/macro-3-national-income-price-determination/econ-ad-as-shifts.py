import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-ad-as-shifts",
    "title": "AD-AS model: demand shocks and supply shocks in the short run",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 3: National Income and Price Determination",
    "ced_topics": ["3.1", "3.3", "3.4", "3.5", "3.6"],
    "concept": "Short-run equilibrium is where aggregate demand meets short-run aggregate supply; an increase in AD raises both real GDP and the price level (output above full employment at LRAS is an inflationary gap), while a negative supply shock shifts SRAS left, raising the price level and lowering real GDP (stagflation)",
    "description": "AD, SRAS and a vertical LRAS meet at full employment (Y = 5, PL = 5); consumer confidence rises, AD shifts right and the equilibrium moves up SRAS to Y = 6, PL = 6, past LRAS (inflationary gap); AD then returns and an oil price shock shifts SRAS left so the equilibrium moves up AD to Y = 4, PL = 6: higher prices with less output (stagflation).",
    "tags": ["aggregate demand", "aggregate supply", "AD-AS model", "SRAS", "LRAS", "demand shock", "supply shock", "stagflation", "price level", "real GDP"],
    "aliases": ["what happens when aggregate demand increases", "what shifts SRAS", "what is stagflation on the AD-AS graph"],
    "example": "start (5, 5); AD right → (6, 6); SRAS left → (4, 6)",
}


class EconAdAsShifts(BoardScene):
    def construct(self):
        self.title("Shocks in the AD-AS model")
        ax, labs = econ_axes("Real GDP", "Price level")
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        lras = line_on(ax, (5, 0.3), (5, 9.6), GREY_A, "LRAS")
        ad = line_on(ax, (1, 9), (8.6, 1.4), C1, "AD")
        sras = line_on(ax, (2, 2), (8.6, 8.6), C2, "SRAS")
        self.play(Create(lras), Create(ad), Create(sras))
        yf = T("Yf", 22, GREY_A).next_to(ax.c2p(5, 0), DOWN, buff=0.1)
        e = Dot(ax.c2p(5, 5), color=HI, radius=0.1)
        self.play(FadeIn(e), FadeIn(yf))
        self.caption("Start at full employment, on LRAS.", wait=0.8)

        ad2 = line_on(ax, (2.4, 9.6), (9.6, 2.4), C1, "AD₂")
        e2 = Dot(ax.c2p(6, 6), color=HI, radius=0.1)
        g2 = dashed_to_axes(ax, 6, 6)
        p = side_panel(T("Confidence rises: AD → right", SMALL, C1), T("PL ↑   real GDP ↑", SMALL, HI),
                       T("Y > Yf: inflationary gap", SMALL, C3), center_x=4.1, width=5.0)
        ghost = ad.copy().set_opacity(0.3)
        self.add(ghost)
        self.play(ReplacementTransform(ad, ad2), Write(p[0]), run_time=1.5)
        self.play(FadeIn(e2), FadeIn(g2), Write(p[1]))
        self.play(Write(p[2]))
        self.caption("More spending: higher prices and more output.", color=C1, wait=1.2)

        ad_back = line_on(ax, (1, 9), (8.6, 1.4), C1, "AD")
        self.play(ReplacementTransform(ad2, ad_back), FadeOut(ghost), FadeOut(e2), FadeOut(g2), FadeOut(p))
        sras2 = line_on(ax, (0.5, 2.5), (6.6, 8.6), C2, "SRAS₂")
        e3 = Dot(ax.c2p(4, 6), color=HI, radius=0.1)
        g3 = dashed_to_axes(ax, 4, 6)
        p2 = side_panel(T("Oil prices jump: SRAS → left", SMALL, C2), T("PL ↑   real GDP ↓", SMALL, HI),
                        T("stagflation", SMALL, C4), center_x=4.1, width=5.0)
        ghost2 = sras.copy().set_opacity(0.3)
        self.add(ghost2)
        self.play(ReplacementTransform(sras, sras2), Write(p2[0]), run_time=1.5)
        self.play(FadeIn(e3), FadeIn(g3), Write(p2[1]))
        self.play(Write(p2[2]))
        self.caption("Higher costs: prices rise while output falls.", color=C2, wait=1.4)
        self.ending("Which curve does the event in your problem shift?")
