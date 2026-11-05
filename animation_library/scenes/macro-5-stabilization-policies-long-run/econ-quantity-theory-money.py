import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-quantity-theory-money",
    "title": "Money growth and inflation: the quantity theory MV = PY",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 5: Long-Run Consequences of Stabilization Policies",
    "ced_topics": ["5.3"],
    "concept": "The equation of exchange MV = PY says money times velocity equals nominal GDP; in the long run velocity is stable and real output Y is set by resources (LRAS), so faster money growth shows up mainly as a higher price level: inflation",
    "description": "Two blocks have areas M × V and P × Y: M = 2 trillion and V = 5 on the left, P = 1 and Y = 10 trillion on the right (10 = 10); with V stable and Y fixed at LRAS, the money block widens to M = 4 so MV = 20, and the price block widens to P = 2 so PY = 20 again: money doubled, prices doubled.",
    "tags": ["quantity theory of money", "equation of exchange", "MV = PY", "velocity of money", "money growth and inflation", "long-run neutrality of money", "price level", "nominal GDP", "printing money", "hyperinflation"],
    "aliases": ["what is MV = PY", "why does printing money cause inflation", "what happens to prices if the money supply doubles"],
    "example": "M = 2, V = 5, P = 1, Y = 10 (trillion); M doubles to 4 → P doubles to 2",
}


class EconQuantityTheoryMoney(BoardScene):
    def construct(self):
        self.title("Money growth and inflation")
        eq = row(T("M", BIG, C2), T("×", BIG), T("V", BIG, C1), T("=", BIG), T("P", BIG, C3), T("×", BIG), T("Y", BIG, HI), buff=0.3)
        eq.move_to([0, 2.2, 0])
        self.play(Write(eq))
        self.caption("Money × velocity = price level × real output.", wait=1.0)

        unit = 0.5

        def blk(w, h, col, lab):
            r = Rectangle(width=w * unit, height=h * unit, stroke_color=col, stroke_width=3, fill_color=col, fill_opacity=0.45)
            return VGroup(r, T(lab, 22).move_to(r))
        lm = blk(2, 5, C2, "M = 2")
        lv = T("× V = 5", SMALL, C1)
        rp = blk(2, 5, C3, "P = 1")
        ry = T("× Y = 10", SMALL, HI)
        lm.move_to([-4.8, -0.4, 0]).align_to([0, -2.4, 0], DOWN)
        lv.next_to(lm, RIGHT, buff=0.2)
        rp.move_to([0.0, -0.4, 0]).align_to([0, -2.4, 0], DOWN)
        ry.next_to(rp, RIGHT, buff=0.2)
        floor = Line([-6.2, -2.4, 0], [3.8, -2.4, 0], color=GREY_B, stroke_width=2)
        lt = T("MV = 10", MID, C2).move_to([-4.0, 1.2, 0])
        rt = T("PY = 10", MID, C3).move_to([0.8, 1.2, 0])
        self.play(Create(floor), GrowFromEdge(lm, DOWN), FadeIn(lv), GrowFromEdge(rp, DOWN), FadeIn(ry), FadeIn(lt), FadeIn(rt))
        self.caption("M = 2 and V = 5: spending of 10 buys Y = 10 at P = 1.", wait=1.2)
        p = side_panel(T("long run:", SMALL), T("V stable", SMALL, C1), T("Y fixed at LRAS", SMALL, HI),
                       center_x=5.4, width=2.6, top=2.6)
        p.move_to([5.6, -0.6, 0])
        self.play(Write(p))
        self.caption("V is stable and Y is set by resources (LRAS).", wait=1.0)
        lm2 = blk(4, 5, C2, "M = 4").align_to(lm, DL)
        lv2 = T("× V = 5", SMALL, C1).next_to(lm2, RIGHT, buff=0.2)
        lt2 = T("MV = 20", MID, C2).move_to(lt)
        self.play(ReplacementTransform(lm, lm2), lv.animate.move_to(lv2), ReplacementTransform(lt, lt2), run_time=1.5)
        self.caption("The money supply doubles...", color=C2, wait=0.8)
        rp2 = blk(4, 5, C3, "P = 2").align_to(rp, DL)
        ry2 = T("× Y = 10", SMALL, HI).next_to(rp2, RIGHT, buff=0.2)
        rt2 = T("PY = 20", MID, C3).move_to(rt)
        self.play(ReplacementTransform(rp, rp2), ry.animate.move_to(ry2), ReplacementTransform(rt, rt2), run_time=1.5)
        self.caption("...so the price level doubles: inflation.", color=C3, wait=1.4)
        self.caption("Long run: money growth shows up as inflation.", color=HI, wait=1.4)
        self.ending("What stays fixed in your problem: V, Y, or both?")
