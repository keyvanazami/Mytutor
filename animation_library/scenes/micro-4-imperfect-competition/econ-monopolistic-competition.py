import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-monopolistic-competition",
    "title": "Monopolistic competition: entry shifts demand until it is tangent to ATC",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 4: Imperfect Competition",
    "ced_topics": ["4.4"],
    "concept": "A monopolistically competitive firm has a downward-sloping demand (differentiated product) and sets MR = MC; short-run profit attracts entry, which takes customers and shifts each firm's demand and MR left until demand just touches ATC, giving zero economic profit with P > MC and output below the minimum-ATC quantity (excess capacity)",
    "description": "A firm's demand, MR, MC and ATC are drawn; at MR = MC the price is above ATC and a profit rectangle fills; new rivals enter, demand and MR slide left and the rectangle shrinks until demand is tangent to ATC, where price = ATC (zero economic profit), P is above MC, and a bracket shows the gap to the minimum of ATC: excess capacity.",
    "tags": ["monopolistic competition", "product differentiation", "long-run equilibrium", "demand tangent to ATC", "zero economic profit", "excess capacity", "entry shifts demand left", "P > MC", "MR = MC", "short-run profit"],
    "aliases": ["why is profit zero in monopolistic competition", "what is excess capacity", "how is monopolistic competition different from perfect competition"],
    "example": "MC and ATC with min ATC 15 dollars at q = 4; demand slides left until tangent to ATC",
}

AVC = lambda q: q * q - 6 * q + 15
ATC = lambda q: AVC(q) + 32 / q
MC = lambda q: 3 * q * q - 12 * q + 15


class EconMonopolisticCompetition(BoardScene):
    def construct(self):
        self.title("Monopolistic competition")
        ax, labs = econ_axes("Output (q)", "Price, cost")
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        atc_p = lambda x: ATC(x / 1.6) / 4
        mc_p = lambda x: MC(x / 1.6) / 4
        slope = -0.8
        xs = np.linspace(2.9, 6.3, 4000)
        der = (atc_p(xs + 1e-4) - atc_p(xs - 1e-4)) / 2e-4
        xt = float(xs[np.argmin(np.abs(der - slope))])
        yt = atc_p(xt)
        a_lr = yt - slope * xt  # long-run demand intercept: P = a + slope x
        mc = ax.plot(mc_p, x_range=[0.64, 8.8], color=C3, stroke_width=4)
        atc = ax.plot(atc_p, x_range=[2.8, 9.6], color=C1, stroke_width=4)
        lab = VGroup(T("MC", 22, C3).next_to(mc.get_end(), UP, buff=0.05), T("ATC", 22, C1).next_to(atc.get_end(), RIGHT, buff=0.08))
        self.play(Create(mc), Create(atc), FadeIn(lab))

        a = ValueTracker(a_lr + 2.4)
        def dline():
            av = a.get_value()
            x1 = min((av - 0.6) / -slope, 9.6)
            return Line(ax.c2p(0, av), ax.c2p(x1, av + slope * x1), color=C2, stroke_width=4)
        def mrline():
            av = a.get_value()
            return Line(ax.c2p(0, av), ax.c2p((av - 0.6) / (-2 * slope), 0.6), color=C4, stroke_width=4)
        def qstar():
            av = a.get_value()
            xx = np.linspace(2.0, 9.0, 3000)
            return float(xx[np.argmin(np.abs(mc_p(xx) - (av + 2 * slope * xx)))])
        D = always_redraw(dline)
        MR = always_redraw(mrline)
        Dl = always_redraw(lambda: T("D", 24, C2).next_to(dline().get_end(), RIGHT, buff=0.1))
        MRl = always_redraw(lambda: T("MR", 24, C4).next_to(mrline().get_end(), RIGHT, buff=0.1))
        self.play(Create(D), Create(MR), FadeIn(Dl), FadeIn(MRl))
        self.caption("A unique product: its own downward-sloping demand.", color=C2, wait=0.8)
        def rect():
            q = qstar()
            p = a.get_value() + slope * q
            c = atc_p(q)
            return Polygon(ax.c2p(0, p), ax.c2p(q, p), ax.c2p(q, c), ax.c2p(0, c), stroke_width=0, fill_color=C2, fill_opacity=0.45)
        guide = always_redraw(lambda: DashedLine(ax.c2p(qstar(), 0), ax.c2p(qstar(), a.get_value() + slope * qstar()), color=HI, stroke_width=3))
        R = always_redraw(rect)
        self.play(Create(guide), FadeIn(R))
        self.caption("At MR = MC, price is above ATC: short-run profit.", color=C2, wait=1.0)
        self.caption("Profit draws in rivals; each firm's demand shrinks.", wait=0)
        self.play(a.animate.set_value(a_lr), run_time=3.5)
        for m in (D, MR, Dl, MRl, guide, R):
            m.clear_updaters()
        self.play(FadeOut(R))
        tan = Dot(ax.c2p(xt, yt), color=HI, radius=0.11)
        mcpt = Dot(ax.c2p(xt, mc_p(xt)), color=C3, radius=0.09)
        pl = T("P = ATC", 22, HI).next_to(tan, UR, buff=0.08)
        self.play(FadeIn(tan, scale=2), Write(pl), FadeIn(mcpt))
        self.caption("Long run: demand just touches ATC, zero profit.", color=HI, wait=1.2)
        br = BraceBetweenPoints(ax.c2p(xt, 0), ax.c2p(6.4, 0), direction=DOWN, color=GREY_A)
        brl = T("excess capacity", 22, GREY_A).next_to(br, DOWN, buff=0.05)
        p = side_panel(T("P = ATC: zero profit", SMALL, HI), T("P > MC: not allocatively efficient", SMALL, C3),
                       T("q below min ATC: excess capacity", SMALL, GREY_A), center_x=4.1, width=5.0)
        self.play(GrowFromCenter(br), Write(brl), Write(p))
        self.caption("But P > MC and output is short of min ATC.", wait=1.6)
        self.ending("Is the firm in your problem in the short or long run?")
