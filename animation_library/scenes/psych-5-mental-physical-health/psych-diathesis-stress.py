import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "psych-diathesis-stress",
    "title": "The diathesis-stress model of psychological disorders",
    "courses": ["AP Psychology"],
    "unit": "Psych 5: Mental and Physical Health",
    "ced_topics": ["5.3"],
    "concept": "A psychological disorder develops when a predisposition (diathesis: genetic, biological or psychological vulnerability) combines with enough environmental stress; the higher the vulnerability, the less stress it takes to cross the threshold",
    "description": "Two people are shown as stacked bars with a dashed threshold line. Person A starts with a tall vulnerability (diathesis) block; a small stress block (a breakup) stacks on top and the total crosses the threshold, so symptoms appear. Person B has a short vulnerability block; the same small stress stays under the line, and only a large pile of stressors (job loss, illness, moving) pushes B over.",
    "tags": ["diathesis-stress model", "vulnerability", "predisposition", "genetic risk", "environmental stressors", "biopsychosocial model", "psychological disorders", "etiology", "nature and nurture", "threshold"],
    "aliases": ["what is the diathesis stress model", "why does stress cause disorders in some people but not others", "genes plus environment and mental illness"],
    "example": "Person A: high vulnerability + small stress crosses the line; Person B: low vulnerability needs much more stress",
}


class PsychDiathesisStress(BoardScene):
    def construct(self):
        self.title("The diathesis-stress model")
        base_y, thr_y = -2.2, 1.3
        floor = Line([-6, base_y, 0], [2.0, base_y, 0], color=GREY_B, stroke_width=3)
        thr = DashedLine([-6, thr_y, 0], [2.0, thr_y, 0], color=RED, stroke_width=3)
        tl = T("threshold", 22, RED).next_to(thr.get_end(), UP, buff=0.08).align_to(thr.get_end(), RIGHT)
        self.play(Create(floor), Create(thr), FadeIn(tl), run_time=0.8)
        xa, xb = -3.8, -0.4

        def blk(x, y0, h, color, label):
            r = Rectangle(width=1.8, height=h, stroke_color=color, stroke_width=3, fill_color=color, fill_opacity=0.45)
            r.move_to([x, y0 + h / 2, 0])
            t = T(label, 22, CHALK).move_to(r)
            if t.width > 1.7:
                t.scale_to_fit_width(1.7)
            return VGroup(r, t)
        na = T("Person A", SMALL, CHALK).move_to([xa, base_y - 0.35, 0])
        nb = T("Person B", SMALL, CHALK).move_to([xb, base_y - 0.35, 0])
        da = blk(xa, base_y, 2.6, C1, "diathesis")
        db = blk(xb, base_y, 1.0, C1, "diathesis")
        key = side_panel(T("diathesis =", SMALL, C1), T("genetic or biological", 24, C1), T("vulnerability", 24, C1),
                         T("stress =", SMALL, C3), T("life events", 24, C3), center_x=4.6, width=3.6, top=2.2, buff=0.15)
        self.play(FadeIn(na), FadeIn(nb), GrowFromEdge(da, DOWN), GrowFromEdge(db, DOWN), FadeIn(key[:3]), run_time=1.2)
        self.caption("Each person starts with some vulnerability.", color=C1, wait=0.8)
        sa = blk(xa, base_y + 2.6, 1.2, C3, "breakup")
        sb = blk(xb, base_y + 1.0, 1.2, C3, "breakup")
        self.play(FadeIn(key[3:]), GrowFromEdge(sa, DOWN), GrowFromEdge(sb, DOWN), run_time=1)
        self.caption("Now the same stress hits both.", color=C3, wait=0.6)
        flag = T("symptoms", SMALL, RED).next_to(sa, UP, buff=0.1)
        self.play(sa[0].animate.set_stroke(RED, 5), FadeIn(flag), Indicate(thr, color=RED))
        self.caption("A crosses the line; B stays under it.", wait=1.2)
        more = VGroup(blk(xb, base_y + 2.2, 0.75, C3, "job loss"), blk(xb, base_y + 2.95, 0.75, C3, "illness"))
        self.play(LaggedStart(*[GrowFromEdge(m, DOWN) for m in more], lag_ratio=0.5), run_time=1.2)
        flag2 = T("symptoms", SMALL, RED).next_to(more, UP, buff=0.1)
        self.play(more[1][0].animate.set_stroke(RED, 5), FadeIn(flag2))
        self.caption("B needs much more stress to cross it.", color=C3, wait=1.0)
        self.caption("Disorder = vulnerability + stress together.", color=HI, wait=1.4)
        self.ending("What is the diathesis and what is the stress in your case?")
