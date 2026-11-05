import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-cost-curves",
    "title": "Short-run cost curves: MC crosses AVC and ATC at their minimums",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 3: Production, Cost, and the Perfect Competition Model",
    "ced_topics": ["3.1", "3.2"],
    "concept": "Marginal cost first falls then rises (diminishing marginal returns); when MC is below an average cost it pulls the average down and when MC is above it pulls the average up, so MC cuts AVC and ATC at their lowest points, and the gap between ATC and AVC is average fixed cost, which shrinks as output grows",
    "description": "MC, AVC and ATC are drawn one by one as U-shaped curves; a vertical marker slides right: while MC is below ATC an arrow on ATC points down, once MC is above it the arrow points up, and dots mark where MC crosses the minimum of AVC (q = 3) and of ATC (q = 4); a brace shows the AFC gap getting smaller.",
    "tags": ["marginal cost", "average total cost", "average variable cost", "average fixed cost", "MC crosses ATC at minimum", "cost curves", "U-shaped cost curve", "diminishing marginal returns", "short-run costs", "marginal average rule"],
    "aliases": ["why does MC cross ATC at its minimum", "how to draw cost curves", "what is the gap between ATC and AVC"],
    "example": "VC = q³ − 6q² + 15q, FC = 32: min AVC 6 at q = 3, min ATC 15 at q = 4",
}

# real units: q (output) and dollars; plotted: x = 1.6 q, y = dollars / 4
AVC = lambda q: q * q - 6 * q + 15
ATC = lambda q: AVC(q) + 32 / q
MC = lambda q: 3 * q * q - 12 * q + 15


class EconCostCurves(BoardScene):
    def construct(self):
        self.title("Cost curves")
        ax, labs = econ_axes("Output (q)", "Cost per unit")
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)

        def curve(fn, lo, hi, col):
            return ax.plot(lambda x: fn(x / 1.6) / 4, x_range=[lo * 1.6, hi * 1.6], color=col, stroke_width=4)
        mc = curve(MC, 0.4, 5.5, C3)
        avc = curve(AVC, 0.4, 6.0, C2)
        atc = curve(ATC, 1.75, 6.0, C1)
        mcl = T("MC", 24, C3).next_to(mc.get_end(), RIGHT, buff=0.1)
        avcl = T("AVC", 24, C2).next_to(avc.get_end(), RIGHT, buff=0.1)
        atcl = T("ATC", 24, C1).next_to(atc.get_end(), RIGHT, buff=0.1)
        self.play(Create(mc), Write(mcl), run_time=1.2)
        self.caption("MC falls, then rises: diminishing marginal returns.", color=C3, wait=0.8)
        self.play(Create(avc), Write(avcl), Create(atc), Write(atcl), run_time=1.5)
        self.caption("Average costs are U-shaped too.", wait=0.6)

        q = ValueTracker(2.0)
        marker = always_redraw(lambda: DashedLine(ax.c2p(1.6 * q.get_value(), 0), ax.c2p(1.6 * q.get_value(), 9.8), color=GREY_B, stroke_width=2))
        md = always_redraw(lambda: Dot(ax.c2p(1.6 * q.get_value(), MC(q.get_value()) / 4), color=C3, radius=0.09))
        ad = always_redraw(lambda: Dot(ax.c2p(1.6 * q.get_value(), ATC(q.get_value()) / 4), color=C1, radius=0.09))
        arr = always_redraw(lambda: Arrow(ad.get_center(), ad.get_center() + (DOWN if MC(q.get_value()) < ATC(q.get_value()) else UP) * 0.8,
                                          buff=0.1, color=HI, stroke_width=5, max_tip_length_to_length_ratio=0.35))
        rule = always_redraw(lambda: side_panel(
            T("MC < ATC → ATC falls" if MC(q.get_value()) < ATC(q.get_value()) else "MC > ATC → ATC rises", SMALL, HI),
            center_x=4.1, width=5.0, top=2.4))
        self.play(FadeIn(marker), FadeIn(md), FadeIn(ad), GrowArrow(arr), FadeIn(rule))
        self.caption("MC below the average pulls the average down.", wait=0.2)
        self.play(q.animate.set_value(3.8), run_time=2.2)
        self.play(q.animate.set_value(5.2), run_time=1.6)
        self.caption("MC above the average pulls it up.", wait=0.8)
        for m in (marker, md, ad, arr, rule):
            m.clear_updaters()
        m1 = Dot(ax.c2p(1.6 * 3, 1.5), color=CHALK, radius=0.11)
        m2 = Dot(ax.c2p(1.6 * 4, 3.75), color=CHALK, radius=0.11)
        br = BraceBetweenPoints(ax.c2p(1.6 * 4.5, AVC(4.5) / 4), ax.c2p(1.6 * 4.5, ATC(4.5) / 4), direction=RIGHT, color=GREY_A)
        brl = T("AFC", 20, GREY_A).next_to(br, RIGHT, buff=0.05)
        p = side_panel(T("MC crosses AVC and ATC", SMALL, HI), T("at their minimum points", SMALL, HI),
                       T("ATC − AVC = AFC (shrinks)", SMALL, GREY_A), center_x=4.1, width=5.0, top=2.4)
        self.play(FadeOut(marker), FadeOut(md), FadeOut(ad), FadeOut(arr), FadeOut(rule), FadeIn(m1, scale=2), FadeIn(m2, scale=2), Write(p[:2]))
        self.play(GrowFromCenter(br), FadeIn(brl), Write(p[2]))
        self.caption("So MC cuts each average curve at its lowest point.", color=HI, wait=1.8)
        self.ending("Is MC above or below the average in your problem?")
