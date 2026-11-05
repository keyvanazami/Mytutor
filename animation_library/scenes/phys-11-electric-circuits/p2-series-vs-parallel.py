import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-series-vs-parallel",
    "title": "Series vs parallel bulbs: current, voltage and brightness",
    "courses": ["AP Physics 2"],
    "unit": "Phys 11: Electric Circuits",
    "ced_topics": ["11.4", "11.5", "11.7"],
    "concept": "Series resistors share one current and split the voltage; parallel branches each get the full voltage and split the current, so the equivalent resistance is smaller, the battery supplies more current and each bulb is brighter",
    "description": "The same 12 V battery drives two identical 6 Ω bulbs, in series on the left and in parallel on the right. Moving charge dots show 1 A through the series loop (12 Ω total), each bulb 6 V and 6 W, dim. In the parallel circuit each branch carries 2 A at 12 V (24 W, bright), the dots crowd to 4 A through the battery (3 Ω total), and the junction splits 4 A into 2 A + 2 A.",
    "tags": ["series circuit", "parallel circuit", "equivalent resistance", "bulb brightness", "electric power P = IV", "current splits at a junction", "Kirchhoff's junction rule", "voltage in parallel", "Ohm's law", "compound circuits"],
    "aliases": ["which bulbs are brighter series or parallel", "why is current the same in series", "why do parallel resistors lower total resistance"],
    "example": "12 V battery, two 6 Ω bulbs: series 1 A, 6 W each; parallel 2 A each, 4 A total, 24 W each",
}


def bulb(p, glow):
    g = Circle(radius=0.5, stroke_width=0).set_fill(YELLOW, glow).move_to(p)
    c = Circle(radius=0.3, color=CHALK, stroke_width=3).set_fill(BOARD, 1).move_to(p)
    x = VGroup(Line(p + UL * 0.21, p + DR * 0.21), Line(p + UR * 0.21, p + DL * 0.21)).set_stroke(CHALK, 2)
    return VGroup(g, c, x)


def battery(p):
    bg = Rectangle(width=0.7, height=0.5, stroke_width=0).set_fill(BOARD, 1).move_to(p)
    long = Line(p + LEFT * 0.35 + UP * 0.1, p + RIGHT * 0.35 + UP * 0.1, color=CHALK, stroke_width=4)
    short = Line(p + LEFT * 0.18 + DOWN * 0.1, p + RIGHT * 0.18 + DOWN * 0.1, color=CHALK, stroke_width=6)
    return VGroup(bg, long, short)


class P2SeriesVsParallel(BoardScene):
    def construct(self):
        self.title("Series vs parallel")
        clock = ValueTracker(0)
        clock.add_updater(lambda m, dt: m.increment_value(dt))
        self.add(clock)
        # series (left)
        sl, sr, sb, st = -6.0, -1.4, -1.5, 1.5
        sloop = Polygon([sl, sb, 0], [sl, st, 0], [sr, st, 0], [sr, sb, 0], color=GREY_A, stroke_width=3)
        sbulbs = VGroup(bulb(np.array([-4.3, st, 0]), 0.15), bulb(np.array([-2.9, st, 0]), 0.15))
        sbat = battery(np.array([sl, 0, 0]))
        # parallel (right)
        pl, pm, pr, pb, pt = 1.4, 3.6, 6.0, -1.5, 1.5
        outer = Polygon([pl, pb, 0], [pl, pt, 0], [pr, pt, 0], [pr, pb, 0], color=GREY_A, stroke_width=3)
        rung = Line([pm, pt, 0], [pm, pb, 0], color=GREY_A, stroke_width=3)
        pbulbs = VGroup(bulb(np.array([pm, 0, 0]), 0.6), bulb(np.array([pr, 0, 0]), 0.6))
        pbat = battery(np.array([pl, 0, 0]))
        hs = T("Series", MID, C1).move_to([(sl + sr) / 2, 2.4, 0])
        hp = T("Parallel", MID, C2).move_to([(pl + pr) / 2, 2.4, 0])
        bl = VGroup(T("12 V", 22).next_to(sbat, LEFT, buff=0.1), T("12 V", 22).next_to(pbat, LEFT, buff=0.1))
        self.play(Create(sloop), Create(outer), Create(rung), FadeIn(sbat), FadeIn(pbat), FadeIn(hs), FadeIn(hp), FadeIn(bl), run_time=1)
        sb_dim = VGroup(*[b[1:] for b in sbulbs])
        pb_dim = VGroup(*[b[1:] for b in pbulbs])
        self.play(FadeIn(sb_dim), FadeIn(pb_dim), run_time=0.5)
        self.caption("Same 12 V battery, two identical 6 Ω bulbs.", wait=1.0)

        def dots(path, n, speed, col):
            def f():
                g = VGroup()
                for k in range(n):
                    a = (k / n + speed * clock.get_value()) % 1
                    g.add(Dot(path.point_from_proportion(a), radius=0.07, color=col))
                return g
            return always_redraw(f)
        # clockwise paths starting bottom-left
        spath = VMobject().set_points_as_corners([[sl, sb, 0], [sl, st, 0], [sr, st, 0], [sr, sb, 0], [sl, sb, 0]])
        pathA = VMobject().set_points_as_corners([[pl, pb, 0], [pl, pt, 0], [pr, pt, 0], [pr, pb, 0], [pl, pb, 0]])
        pathB = VMobject().set_points_as_corners([[pl, pb, 0], [pl, pt, 0], [pm, pt, 0], [pm, pb, 0], [pl, pb, 0]])
        sd = dots(spath, 14, 0.06, C1)
        pdA = dots(pathA, 14, 0.12, C2)
        pdB = dots(pathB, 10, 0.17, C2)
        self.add(sd)
        self.play(FadeIn(sbulbs[0][0]), FadeIn(sbulbs[1][0]), run_time=0.5)
        sl1 = T("R = 12 Ω   I = 1 A", SMALL, C1).move_to([(sl + sr) / 2, -2.15, 0])
        self.play(Write(sl1))
        self.caption("Series: one path, 12 Ω total, 1 A everywhere.", color=C1, wait=1.0)
        v1 = VGroup(T("6 V", 22, HI).next_to(sbulbs[0][1], DOWN, buff=0.15), T("6 V", 22, HI).next_to(sbulbs[1][1], DOWN, buff=0.15))
        self.play(FadeIn(v1))
        self.caption("Each series bulb gets 6 V: 6 W, dim.", wait=1.0)
        self.add(pdA, pdB)
        self.play(FadeIn(pbulbs[0][0]), FadeIn(pbulbs[1][0]), run_time=0.5)
        v2 = VGroup(T("12 V, 2 A", 22, HI).next_to(pbulbs[0][1], LEFT, buff=0.3),
                    T("12 V, 2 A", 22, HI).next_to(pbulbs[1][1], LEFT, buff=0.3))
        self.play(FadeIn(v2))
        self.caption("Parallel: each bulb gets the full 12 V and 2 A.", color=C2, wait=1.2)
        sl2 = T("R = 3 Ω   I = 4 A", SMALL, C2).move_to([(pl + pr) / 2, -2.15, 0])
        ring = Circle(radius=0.3, color=C3, stroke_width=4).move_to([pm, pt, 0])
        self.play(Write(sl2), Create(ring))
        self.caption("Junction: 4 A in = 2 A + 2 A out.", color=C3, wait=1.2)
        self.caption("Parallel bulbs: 24 W each, much brighter.", color=HI, wait=1.3)
        self.ending("Is each of your resistors in series or in parallel?")
