import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-kirchhoff-loop",
    "title": "Kirchhoff's loop rule: potential rises and drops add to zero",
    "courses": ["AP Physics 2"],
    "unit": "Phys 11: Electric Circuits",
    "ced_topics": ["11.6"],
    "concept": "Going once around any closed loop, the potential rises across batteries and drops across resistors (by IR) add up to zero, because electric potential energy is conserved",
    "description": "A 12 V battery drives 2 A through a 4 Ω and a 2 Ω resistor. A walker goes clockwise around the loop while a graph traces the potential: up 12 V through the battery, flat along wires, down 8 V across the 4 Ω resistor, down 4 V across the 2 Ω resistor, back to 0 V at the start. A panel adds +12 − 8 − 4 = 0.",
    "tags": ["Kirchhoff's loop rule", "voltage drops", "potential difference", "sum of voltages zero", "conservation of energy circuits", "IR drop", "series resistors voltage", "electric potential around a loop", "emf", "circuit analysis"],
    "aliases": ["how do I use Kirchhoff's loop rule", "why do the voltages around a loop add to zero", "how do I find the voltage across each resistor"],
    "example": "12 V battery, 4 Ω and 2 Ω in series, I = 2 A: drops of 8 V and 4 V",
}

SEG = [(0, 0), (1.5, 0), (2.3, 12), (5.0, 12), (6.6, 4), (8.9, 4), (10.5, 0), (15.6, 0)]


def vof(s):
    xs, ys = zip(*SEG)
    return float(np.interp(s, xs, ys))


def zig(a, b, n=6, w=0.18):
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    d = b - a
    p = np.array([-d[1], d[0], 0]) / np.linalg.norm(d)
    pts = [a]
    for i in range(n):
        pts.append(a + d * (i + 0.5) / n + p * w * (1 if i % 2 == 0 else -1))
    pts.append(b)
    return VMobject(color=C3, stroke_width=4).set_points_as_corners(pts)


class P2KirchhoffLoop(BoardScene):
    def construct(self):
        self.title("Kirchhoff's loop rule")
        l, r, b, t = -5.6, -1.8, -2.0, 1.8
        corners = [[l, b, 0], [l, t, 0], [r, t, 0], [r, b, 0], [l, b, 0]]
        wire = VMobject(color=GREY_A, stroke_width=3).set_points_as_corners(corners)
        # battery on left side at lengths 1.5..2.3 (y = b+1.5 .. b+2.3)
        y0, y1 = b + 1.5, b + 2.3
        gap1 = Line([l, y0, 0], [l, y1, 0], color=BOARD, stroke_width=8)
        bat = VGroup(Line([l - 0.18, y0 + 0.2, 0], [l + 0.18, y0 + 0.2, 0], stroke_width=7),
                     Line([l - 0.38, y1 - 0.2, 0], [l + 0.38, y1 - 0.2, 0], stroke_width=4),
                     Line([l, y0, 0], [l, y0 + 0.2, 0], stroke_width=3), Line([l, y1 - 0.2, 0], [l, y1, 0], stroke_width=3)).set_color(CHALK)
        x0, x1 = l + 1.2, l + 2.8
        gap2 = Line([x0, t, 0], [x1, t, 0], color=BOARD, stroke_width=8)
        r1 = zig([x0, t, 0], [x1, t, 0])
        z0, z1 = t - 1.1, t - 2.7
        gap3 = Line([r, z0, 0], [r, z1, 0], color=BOARD, stroke_width=8)
        r2 = zig([r, z0, 0], [r, z1, 0])
        labs = VGroup(T("12 V", SMALL).next_to(bat, LEFT, buff=0.15), T("4 Ω", SMALL, C3).next_to(r1, UP, buff=0.15),
                      T("2 Ω", SMALL, C3).next_to(r2, RIGHT, buff=0.15))
        self.play(Create(wire), run_time=0.8)
        self.add(gap1, gap2, gap3)
        self.play(FadeIn(bat), Create(r1), Create(r2), FadeIn(labs), run_time=0.8)
        iarr = vec([l + 0.4, b + 0.35, 0], [l + 0.4, b + 1.15, 0], color=C1, label="I = 2 A", label_dir=RIGHT, size=22)
        self.play(GrowArrow(iarr[0]), FadeIn(iarr[1]))
        self.caption("12 V battery, 4 Ω + 2 Ω: I = 12/6 = 2 A.", wait=1.0)
        ax = Axes(x_range=[0, 15.6, 15.6], y_range=[0, 14, 4], x_length=5.4, y_length=3.4,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.15, "include_ticks": False})
        ax.move_to([3.7, 0.4, 0])
        yl = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(0, v), LEFT, buff=0.12) for v in (0, 4, 8, 12)])
        ticks = VGroup(*[Line(ax.c2p(0, v) + LEFT * 0.06, ax.c2p(0, v) + RIGHT * 0.06, color=GREY_B) for v in (4, 8, 12)])
        axl = VGroup(T("V (volts)", 22, GREY_A).next_to(ax.y_axis, UP, buff=0.1),
                     T("around the loop →", 22, GREY_A).next_to(ax.x_axis, DOWN, buff=0.15))
        self.play(Create(ax), FadeIn(yl), FadeIn(ticks), FadeIn(axl), run_time=0.8)
        path = VMobject().set_points_as_corners(corners)
        s = ValueTracker(0.0)
        walker = always_redraw(lambda: Dot(path.point_from_proportion(min(s.get_value() / 15.6, 1)), radius=0.12, color=HI))

        def trace():
            ss = np.linspace(0, max(s.get_value(), 0.01), 120)
            return VMobject(color=HI, stroke_width=4).set_points_as_corners([ax.c2p(x, vof(x)) for x in ss])
        tr = always_redraw(trace)
        gd = always_redraw(lambda: Dot(ax.c2p(s.get_value(), vof(s.get_value())), radius=0.09, color=HI))
        self.add(tr, walker, gd)
        self.caption("Walk around the loop and track the potential.", wait=0.2)
        self.play(s.animate.set_value(4.0), run_time=2.0, rate_func=linear)
        up = T("+12", 24, C2).next_to(ax.c2p(2.3, 7), RIGHT, buff=0.12)
        self.play(FadeIn(up))
        self.caption("Through the battery: up 12 V.", color=C2, wait=0.2)
        self.play(s.animate.set_value(15.6), run_time=4.0, rate_func=linear)
        d1 = T("−8", 24, C3).next_to(ax.c2p(5.8, 8), RIGHT, buff=0.15)
        d2 = T("−4", 24, C3).next_to(ax.c2p(9.7, 2), RIGHT, buff=0.15)
        self.play(FadeIn(d1), FadeIn(d2))
        self.caption("Each resistor drops IR: 2×4 = 8 V, 2×2 = 4 V.", color=C3, wait=1.4)
        sm = T("+12 − 8 − 4 = 0", MID, HI).move_to([3.7, -2.2, 0])
        self.play(Write(sm))
        self.caption("Back at the start: the changes add to zero.", color=HI, wait=1.5)
        self.ending("Walk your loop: do the rises and drops add to zero?")
