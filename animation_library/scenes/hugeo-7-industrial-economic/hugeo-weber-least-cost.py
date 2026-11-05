import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-weber-least-cost",
    "title": "Weber's least cost theory: bulk-reducing vs bulk-gaining industries",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 7: Industrial and Economic Development Patterns and Processes",
    "ced_topics": ["7.2"],
    "concept": "Weber's least cost theory says a factory locates where total costs of transport, labor and agglomeration are lowest; a bulk-reducing (weight-losing) industry locates near its raw materials, and a bulk-gaining (weight-gaining) industry locates near its market",
    "description": "A location triangle links two raw-material sites and a market. For copper smelting, a bulk-reducing industry, heavy ore trucks (big blocks) and light refined copper (small block) are compared: the factory dot slides toward the mine, shortening the heavy trip. For soft-drink bottling, a bulk-gaining industry that adds water, the light inputs are cheaper to ship than heavy bottled drinks, so the factory dot slides to the market. Labor and agglomeration are noted as other cost factors.",
    "tags": ["Weber least cost theory", "industrial location", "bulk-reducing industry", "bulk-gaining industry", "weight-losing", "weight-gaining", "transportation costs", "agglomeration", "location triangle", "secondary sector"],
    "aliases": ["what is Weber's least cost theory", "why do copper smelters locate near mines", "bulk gaining vs bulk reducing industry"],
    "example": "copper smelting near the mine (bulk-reducing); soft-drink bottling near the market (bulk-gaining)",
}


class HugeoWeberLeastCost(BoardScene):
    def construct(self):
        self.title("Weber's least cost theory")
        mine = np.array([-5.0, 1.6, 0])
        other = np.array([-5.0, -1.9, 0])
        market = np.array([1.2, -0.15, 0])

        def site(p, label, col):
            return VGroup(Square(side_length=0.5, color=col, stroke_width=3).set_fill(col, 0.5).move_to(p),
                          T(label, 22, col).next_to(p, UP, buff=0.35))
        m = site(mine, "raw material 1", C3)
        o = site(other, "raw material 2", C3)
        mk = site(market, "market", C2)
        tri = VGroup(DashedLine(mine, other, color=GREY_D), DashedLine(other, market, color=GREY_D), DashedLine(market, mine, color=GREY_D))
        self.play(FadeIn(m), FadeIn(o), FadeIn(mk), Create(tri), run_time=1)
        f = Dot((mine + other + market) / 3, radius=0.17, color=HI)
        fl = always_redraw(lambda: T("factory", 22, HI).next_to(f, DOWN, buff=0.12))
        lines = always_redraw(lambda: VGroup(Line(mine, f.get_center(), color=C3, stroke_width=3),
                                             Line(other, f.get_center(), color=C3, stroke_width=3),
                                             Line(f.get_center(), market, color=C2, stroke_width=3)))
        self.play(FadeIn(f), FadeIn(fl), Create(lines))
        self.caption("Put the factory where total costs are lowest.", wait=0.8)

        p1 = side_panel(T("copper smelting", MID, C3), T("bulk-reducing:", SMALL, HI),
                        T("10 t ore → 1 t copper", SMALL), T("ship the light product", SMALL),
                        center_x=4.6, width=4.0, top=2.6, buff=0.22)
        heavy = Rectangle(width=1.1, height=0.6, color=C3, stroke_width=2).set_fill(C3, 0.6)
        light = Rectangle(width=0.35, height=0.2, color=C2, stroke_width=2).set_fill(C2, 0.6)
        VGroup(heavy, light).arrange(RIGHT, buff=0.6).next_to(p1, DOWN, buff=0.35)
        hl = T("in", 22, C3).next_to(heavy, DOWN, buff=0.08)
        ll = T("out", 22, C2).next_to(light, DOWN, buff=0.08)
        self.play(FadeIn(p1), FadeIn(heavy), FadeIn(light), FadeIn(hl), FadeIn(ll))
        self.play(f.animate.move_to(mine + np.array([0.5, -0.6, 0])), run_time=1.6)
        self.caption("Bulk-reducing: locate near the raw materials.", color=C3, wait=1.2)

        p2 = side_panel(T("soft-drink bottling", MID, C2), T("bulk-gaining:", SMALL, HI),
                        T("adds water: heavier", SMALL), T("ship the light inputs", SMALL),
                        center_x=4.6, width=4.0, top=2.6, buff=0.22)
        heavy2 = Rectangle(width=0.35, height=0.2, color=C3, stroke_width=2).set_fill(C3, 0.6).move_to(heavy)
        light2 = Rectangle(width=1.1, height=0.6, color=C2, stroke_width=2).set_fill(C2, 0.6).move_to(light)
        self.play(ReplacementTransform(p1, p2), Transform(heavy, heavy2), Transform(light, light2), run_time=1)
        self.play(f.animate.move_to(market + np.array([-0.6, 0.0, 0])), run_time=1.6)
        self.caption("Bulk-gaining: locate near the market.", color=C2, wait=1.2)
        self.caption("Labor and agglomeration costs can pull it too.", wait=1.2)
        self.ending("Does your product lose or gain weight when made?")
