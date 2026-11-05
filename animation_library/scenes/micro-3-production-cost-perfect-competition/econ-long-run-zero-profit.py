import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-long-run-zero-profit",
    "title": "Perfect competition in the long run: entry drives profit to zero",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 3: Production, Cost, and the Perfect Competition Model",
    "ced_topics": ["3.6", "3.7"],
    "concept": "Positive economic profit attracts new firms; entry shifts market supply right and lowers the price until it equals the minimum of ATC, so in long-run equilibrium firms earn zero economic profit and produce at the lowest average cost (productively and allocatively efficient)",
    "description": "Side by side, the market graph (S and D) sets a price of 30 dollars that the firm graph takes as P = MR; the firm's profit rectangle shows, new firms enter so market supply slides right, the price line drops in both graphs at once until it touches the bottom of ATC at 15 dollars and the profit rectangle shrinks to nothing.",
    "tags": ["long-run equilibrium", "perfect competition", "entry and exit", "zero economic profit", "normal profit", "market and firm graphs", "price equals minimum ATC", "productive efficiency", "allocative efficiency", "P = MC = min ATC"],
    "aliases": ["why is profit zero in the long run", "what happens when firms enter the market", "side by side market and firm graph"],
    "example": "market price falls from 30 to 15 dollars = min ATC as firms enter",
}

AVC = lambda q: q * q - 6 * q + 15
ATC = lambda q: AVC(q) + 32 / q
MC = lambda q: 3 * q * q - 12 * q + 15


class EconLongRunZeroProfit(BoardScene):
    def construct(self):
        self.title("Long run: profits attract entry")
        axm, lm = econ_axes("Q (market)", "Price", x_len=4.4, y_len=4.2, size=20)
        axf, lf = econ_axes("q (firm)", "Price", x_len=4.4, y_len=4.2, size=20)
        VGroup(axm, lm).move_to([-3.9, -0.2, 0])
        VGroup(axf, lf).move_to([2.6, -0.2, 0])
        tm = T("Market", SMALL, GREY_A).next_to(axm, UP, buff=0.05).shift(RIGHT * 0.5)
        tf = T("Firm", SMALL, GREY_A).next_to(axf, UP, buff=0.05).shift(RIGHT * 0.5)
        self.play(Create(axm), FadeIn(lm), Create(axf), FadeIn(lf), FadeIn(tm), FadeIn(tf), run_time=1)
        d = line_on(axm, (1, 9), (9, 1), C1, "D", size=22)
        s1 = line_on(axm, (0.3, 5.3), (4.5, 9.5), C2, "S₁", size=22)
        self.play(Create(d), Create(s1))
        F = lambda q, v: axf.c2p(1.6 * q, v / 4)
        mc = axf.plot(lambda x: MC(x / 1.6) / 4, x_range=[0.64, 8.8], color=C3, stroke_width=4)
        atc = axf.plot(lambda x: ATC(x / 1.6) / 4, x_range=[2.8, 9.6], color=C1, stroke_width=4)
        fl = VGroup(T("MC", 22, C3).next_to(mc.get_end(), UP, buff=0.05), T("ATC", 22, C1).next_to(atc.get_end(), RIGHT, buff=0.08))
        self.play(Create(mc), Create(atc), FadeIn(fl))

        y = ValueTracker(7.5)
        span = always_redraw(lambda: DashedLine(axm.c2p(10 - y.get_value(), y.get_value()), axf.c2p(9.8, y.get_value()), color=HI, stroke_width=3))
        dot = always_redraw(lambda: Dot(axm.c2p(10 - y.get_value(), y.get_value()), color=HI, radius=0.1))

        def qf():
            v = y.get_value() * 4
            return (12 + np.sqrt(144 - 12 * (15 - v))) / 6
        prof = always_redraw(lambda: Polygon(F(0, y.get_value() * 4), F(qf(), y.get_value() * 4), F(qf(), ATC(qf())), F(0, ATC(qf())),
                                             stroke_width=0, fill_color=C2, fill_opacity=0.5))
        mr = T("P = MR", 20, HI).next_to(axf.c2p(0.2, 7.5), UR, buff=0.08)
        self.play(Create(span), FadeIn(dot), FadeIn(mr))
        self.caption("The market sets the price; the firm takes it.", color=HI, wait=0.6)
        self.play(FadeIn(prof))
        self.caption("Here firms earn economic profit...", color=C2, wait=0.8)
        s2 = line_on(axm, (3, 0.5), (9.5, 7), C2, "S₂", size=22)
        arr = Arrow(axm.c2p(3.2, 8), axm.c2p(6.2, 8), buff=0, color=C2, stroke_width=5)
        self.play(GrowArrow(arr))
        self.caption("...so new firms enter and market supply grows.", color=C2, wait=0.3)
        self.play(ReplacementTransform(s1, s2), y.animate.set_value(3.75), FadeOut(mr), run_time=3)
        self.wait(0.3)
        for m in (span, dot, prof):
            m.clear_updaters()
        lo = Dot(F(4, 15), color=CHALK, radius=0.11)
        self.play(FadeOut(prof), FadeOut(arr), FadeIn(lo, scale=2))
        self.caption("Price falls to minimum ATC: zero economic profit.", color=HI, wait=1.5)
        self.caption("Long run: P = MC = minimum ATC.", wait=1.4)
        self.ending("Is the firm in your problem earning profit or a loss?")
