import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-rolling-race",
    "title": "Rolling race: hoop versus solid disk",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 6: Energy and Momentum of Rotating Systems",
    "ced_topics": ["6.1", "6.5"],
    "concept": "An object rolling without slipping splits its kinetic energy between translation ½mv² and rotation ½Iω²; the more of its mass is far from the axis (bigger I/mR²), the more energy goes into spinning and the slower it moves down the ramp",
    "description": "A hoop (I = mR²) and a solid disk (I = ½mR²) of the same mass and radius roll down identical ramps from 2.7 m high. The disk pulls ahead and reaches the bottom when the hoop is only three quarters of the way down. Energy bars show why: at the bottom the disk has 2/3 of mgh as translational energy (v = √(4gh/3) = 6 m/s) while the hoop splits it half and half (v = √(gh) ≈ 5.2 m/s).",
    "tags": ["rolling without slipping", "rotational kinetic energy", "hoop vs disk", "rolling race", "translational and rotational kinetic energy", "moment of inertia rolling", "v = omega R", "energy conservation rolling", "which reaches the bottom first", "rolling down incline"],
    "aliases": ["which rolls down a ramp faster a hoop or a disk", "how do I use energy for a rolling object", "why does mass not matter for the rolling race"],
    "example": "h = 2.7 m, g = 10 m/s²: disk v = √(4gh/3) = 6 m/s, hoop v = √(gh) ≈ 5.2 m/s; disk K split 2/3 : 1/3, hoop 1/2 : 1/2",
}


class MechRollingRace(BoardScene):
    def construct(self):
        self.title("Hoop vs disk down a ramp")
        R = 0.32
        ramps, starts, ends = VGroup(), [], []
        for top_y in (2.55, -0.05):
            A = np.array([-6.3, top_y, 0])
            B = np.array([0.6, top_y - 2.0, 0])
            ramps.add(Line(A, B, color=GREY_B, stroke_width=4))
            u = (B - A) / np.linalg.norm(B - A)
            n = np.array([-u[1], u[0], 0])
            starts.append(A + u * 0.5 + n * R)
            ends.append(B - u * 0.5 + n * R)
        names = VGroup(T("disk  I = ½mR²", SMALL, C2).move_to([3.4, 1.85, 0]),
                       T("hoop  I = mR²", SMALL, C3).move_to([3.4, -0.75, 0]))
        self.play(Create(ramps), FadeIn(names), run_time=0.9)
        t = ValueTracker(0)
        Ltot = np.linalg.norm(ends[0] - starts[0])

        def roller(i, frac, col, solid):
            def f():
                s = Ltot * min(1.0, frac * t.get_value() ** 2)
                p = starts[i] + (ends[i] - starts[i]) * s / Ltot
                c = Circle(radius=R, color=col, stroke_width=5)
                if solid:
                    c.set_fill(col, 0.5)
                spoke = Line(p, p + R * np.array([np.cos(-s / R), np.sin(-s / R), 0]), color=CHALK, stroke_width=3)
                return VGroup(c.move_to(p), spoke)
            return always_redraw(f)

        disk = roller(0, 1.0, C2, True)
        hoop = roller(1, 0.75, C3, False)
        self.play(FadeIn(disk), FadeIn(hoop))
        self.caption("Same mass, same radius, same height: 2.7 m.", wait=1.0)
        self.play(t.animate.set_value(1.0), run_time=3.0, rate_func=linear)
        self.caption("The disk wins; the hoop is only 3/4 of the way.", wait=1.6)

        def bars(y, tr, rot, col):
            w = 3.6
            a = Rectangle(width=w * tr, height=0.4, stroke_width=0, fill_color=col, fill_opacity=0.8)
            b = Rectangle(width=w * rot, height=0.4, stroke_width=0, fill_color=GREY_B, fill_opacity=0.6)
            VGroup(a, b).arrange(RIGHT, buff=0).move_to([3.4, y, 0])
            la = T("move", 22, CHALK).move_to(a)
            lb = T("spin", 22, BOARD).move_to(b)
            return VGroup(a, b, la, lb)

        bd = bars(1.25, 2 / 3, 1 / 3, C2)
        bh = bars(-1.35, 1 / 2, 1 / 2, C3)
        self.play(FadeIn(bd), FadeIn(bh))
        self.caption("mgh splits into moving and spinning energy.", wait=1.6)
        vd = T("v = √(4gh/3) = 6 m/s", SMALL, C2).move_to([3.4, 0.6, 0])
        vh = T("v = √(gh) ≈ 5.2 m/s", SMALL, C3).move_to([3.4, -2.0, 0])
        self.play(Write(vd), Write(vh))
        self.caption("Mass far from the axis spins more, moves less.", wait=1.4)
        self.play(t.animate.set_value(1.155), run_time=0.6, rate_func=linear)
        self.ending("How is the mass spread out in your rolling object?")
