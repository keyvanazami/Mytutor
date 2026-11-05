import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-comparative-advantage",
    "title": "Comparative advantage and gains from trade",
    "courses": ["AP Microeconomics", "AP Macroeconomics"],
    "unit": "Micro 1: Basic Economic Concepts",
    "ced_topics": ["1.3", "1.4"],
    "concept": "A producer has a comparative advantage in the good it makes at the lower opportunity cost; if each specializes in that good and they trade at terms between their opportunity costs, both can consume beyond their own PPCs",
    "description": "Country A can make 20 wheat or 10 cloth, Country B 12 wheat or 12 cloth: their straight-line PPCs are drawn, the opportunity cost of 1 cloth is 2 wheat for A and 1 wheat for B, so A specializes in wheat and B in cloth; trading 6 wheat for 4 cloth puts both consumption points (14 wheat, 4 cloth) and (6 wheat, 8 cloth) outside their PPCs.",
    "tags": ["comparative advantage", "absolute advantage", "opportunity cost", "specialization", "gains from trade", "terms of trade", "output method", "linear PPC", "trade benefits both", "lower opportunity cost"],
    "aliases": ["who has the comparative advantage", "how to find terms of trade that benefit both", "why trade if one country is better at everything"],
    "example": "A: 20 wheat or 10 cloth; B: 12 wheat or 12 cloth; trade 6 wheat for 4 cloth",
}


class EconComparativeAdvantage(BoardScene):
    def construct(self):
        self.title("Comparative advantage")
        groups = []
        for name, w, c, col, xshift in (("Country A", 20, 10, C1, -5.0), ("Country B", 12, 12, C2, -1.4)):
            ax, labs = econ_axes("Cloth", "Wheat", x_len=3.0, y_len=4.0, size=20)
            VGroup(ax, labs).move_to([xshift + 1.5, -0.3, 0])
            ppc = Line(ax.c2p(0, w / 2.5), ax.c2p(c / 2, 0), color=col, stroke_width=5)
            wl = T(str(w), 22, col).next_to(ax.c2p(0, w / 2.5), LEFT, buff=0.1)
            cl = T(str(c), 22, col).next_to(ax.c2p(c / 2, 0), DOWN, buff=0.1)
            nm = T(name, SMALL, col).next_to(ax.c2p(5, 10), UP, buff=0.35)
            groups.append((ax, labs, ppc, wl, cl, nm))
        for ax, labs, ppc, wl, cl, nm in groups:
            self.play(Create(ax), FadeIn(labs), Write(nm), run_time=0.6)
            self.play(Create(ppc), FadeIn(wl), FadeIn(cl), run_time=0.7)
        self.caption("One day of work: all wheat, all cloth, or a mix.", wait=1.2)

        oa = T("A: 1 cloth costs 2 wheat", SMALL, C1)
        ob = T("B: 1 cloth costs 1 wheat", SMALL, C2)
        sa = T("B: cloth (lower cost)", SMALL, HI)
        sb = T("A: wheat (lower cost)", SMALL, HI)
        res = T("both beyond their PPCs", SMALL, C3)
        side_panel(oa, ob, sa, sb, res, center_x=4.7, width=4.0, top=2.4)
        self.play(Write(oa), Indicate(groups[0][2], color=C1))
        self.play(Write(ob), Indicate(groups[1][2], color=C2))
        self.caption("Compare opportunity costs, not total output.", wait=1.3)
        da = Dot(groups[0][0].c2p(0, 8), color=HI, radius=0.11)
        db = Dot(groups[1][0].c2p(6, 0), color=HI, radius=0.11)
        self.play(Write(sb), Write(sa), FadeIn(da, scale=2), FadeIn(db, scale=2))
        self.caption("Each specializes where its opportunity cost is lower.", color=HI, wait=1.3)

        tr = Arrow(groups[0][0].c2p(3.5, 8), groups[1][0].c2p(0, 8), buff=0.15, color=C3, stroke_width=4)
        tl = T("6 wheat ⇄ 4 cloth", 22, C3).next_to(tr, DOWN, buff=0.1)
        self.play(GrowArrow(tr), Write(tl))
        ca = Dot(groups[0][0].c2p(2, 5.6), color=C3, radius=0.11)
        cb = Dot(groups[1][0].c2p(4, 2.4), color=C3, radius=0.11)
        la = T("14 W, 4 C", 20, C3).next_to(ca, RIGHT, buff=0.1)
        lb = T("6 W, 8 C", 20, C3).next_to(cb, RIGHT, buff=0.1)
        self.play(TransformFromCopy(da, ca), TransformFromCopy(db, cb), FadeIn(la), FadeIn(lb), Write(res))
        self.caption("Trade at 1.5 wheat per cloth: both gain.", color=C3, wait=1.8)
        self.ending("Who gives up less to make each good in your problem?")
