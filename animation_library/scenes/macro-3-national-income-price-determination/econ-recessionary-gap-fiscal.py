import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-recessionary-gap-fiscal",
    "title": "Closing a recessionary gap with expansionary fiscal policy",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 3: National Income and Price Determination",
    "ced_topics": ["3.5", "3.8"],
    "concept": "When short-run equilibrium output is below full-employment output (LRAS) there is a recessionary gap with unemployment above the natural rate; expansionary fiscal policy (more government purchases or lower taxes) shifts AD right, and the needed change in spending is the gap divided by the multiplier",
    "description": "AD₁ meets SRAS at Y₁, left of LRAS at Yf, and the distance is bracketed as a 200 billion dollar recessionary gap; the government raises purchases, AD shifts right to AD₂ and the equilibrium slides up SRAS to Yf with a higher price level; a panel works out that with MPC = 0.75 (multiplier 4) G must rise by 200 ÷ 4 = 50 billion dollars.",
    "tags": ["recessionary gap", "negative output gap", "expansionary fiscal policy", "government spending", "tax cut", "AD shifts right", "full employment output", "LRAS", "multiplier", "how much should G increase"],
    "aliases": ["how to close a recessionary gap", "how much should government spending increase", "expansionary fiscal policy graph"],
    "example": "gap 200 billion dollars, MPC 0.75 → multiplier 4 → ΔG = 50 billion",
}


class EconRecessionaryGapFiscal(BoardScene):
    def construct(self):
        self.title("Fiscal policy for a recession")
        ax, labs = econ_axes("Real GDP", "Price level")
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        lras = line_on(ax, (6, 0.3), (6, 9.6), GREY_A, "LRAS")
        sras = line_on(ax, (1, 1), (8.8, 8.8), C2, "SRAS")
        ad = line_on(ax, (0.5, 7.5), (6.8, 1.2), C1, "AD₁")
        self.play(Create(lras), Create(sras), Create(ad))
        e = Dot(ax.c2p(4, 4), color=HI, radius=0.1)
        g = dashed_to_axes(ax, 4, 4)
        y1 = T("Y₁", 22, HI).next_to(ax.c2p(4, 0), DOWN, buff=0.1)
        yf = T("Yf", 22, GREY_A).next_to(ax.c2p(6, 0), DOWN, buff=0.1)
        self.play(FadeIn(e), FadeIn(g), FadeIn(y1), FadeIn(yf))
        br = BraceBetweenPoints(ax.c2p(4, 0.3), ax.c2p(6, 0.3), direction=UP, color=C4)
        brl = T("gap", 22, C4).next_to(br, UP, buff=0.05)
        self.play(GrowFromCenter(br), FadeIn(brl))
        self.caption("Output below full employment: a recessionary gap.", color=C4, wait=1.2)

        p = side_panel(T("gap = $200 billion", SMALL, C4), T("MPC = 0.75 → multiplier 4", SMALL),
                       T("ΔG = 200 ÷ 4 = $50 billion", SMALL, HI), T("(or cut taxes)", SMALL, GREY_A), center_x=4.1, width=5.0)
        self.play(Write(p[:2]))
        self.play(Write(p[2]))
        self.caption("Spending needed = gap ÷ multiplier.", color=HI, wait=1.2)
        ad2 = line_on(ax, (2.5, 9.5), (9.3, 2.7), C1, "AD₂")
        ghost = ad.copy().set_opacity(0.3)
        self.add(ghost)
        arr = Arrow(ax.c2p(1.6, 6.8), ax.c2p(3.4, 6.8), buff=0, color=C1, stroke_width=5)
        self.play(GrowArrow(arr), Write(p[3]))
        self.play(ReplacementTransform(ad, ad2), FadeOut(br), FadeOut(brl), run_time=1.6)
        e2 = Dot(ax.c2p(6, 6), color=HI, radius=0.1)
        g2 = dashed_to_axes(ax, 6, 6)
        self.play(e.animate.set_opacity(0.3), FadeIn(e2), FadeIn(g2))
        self.caption("G rises: AD shifts right to full employment.", color=C1, wait=1.2)
        self.caption("Output back to Yf; the price level is a bit higher.", wait=1.4)
        self.ending("Is your problem's gap recessionary or inflationary?")
