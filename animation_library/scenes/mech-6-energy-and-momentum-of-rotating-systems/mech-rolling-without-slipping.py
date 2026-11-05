import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-rolling-without-slipping",
    "title": "Rolling without slipping: v = ωR and the contact point at rest",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 6: Energy and Momentum of Rotating Systems",
    "ced_topics": ["6.5"],
    "concept": "When a wheel rolls without slipping its center moves at v = ωR; every point's velocity is the center's velocity plus the spin velocity, so the point touching the ground is momentarily at rest and the top moves at 2v",
    "description": "A 0.5 m radius wheel spins at 4 rad/s while rolling: in one turn it moves exactly one circumference along the ground, so the center moves at v = ωR = 2 m/s. Arrows at the top, center and bottom add the forward 2 m/s to the spin's ±2 m/s: 4 m/s at the top, 2 m/s at the center, 0 at the contact point. A dot on the rim traces a cycloid that touches the ground with zero speed.",
    "tags": ["rolling without slipping", "v = omega R", "contact point at rest", "top of wheel moves 2v", "cycloid", "rolling condition", "static friction rolling", "translation plus rotation", "angular speed and linear speed"],
    "aliases": ["why is the bottom of a rolling wheel not moving", "how fast is the top of a rolling wheel", "what does rolling without slipping mean"],
    "example": "R = 0.5 m, ω = 4 rad/s: v_center = 2 m/s, v_top = 4 m/s, v_bottom = 0",
}


class MechRollingWithoutSlipping(BoardScene):
    def construct(self):
        self.title("Rolling without slipping")
        gy = -1.3
        R = 1.0
        fl = ground(13.0, y=gy)
        x0 = -5.0
        s = ValueTracker(0)  # distance rolled on screen

        def wheel():
            c = np.array([x0 + s.get_value(), gy + R, 0])
            th = -s.get_value() / R
            g = VGroup(Circle(radius=R, color=C1, stroke_width=5).move_to(c))
            for k in range(4):
                a = th + k * PI / 2
                g.add(Line(c, c + R * np.array([np.cos(a), np.sin(a), 0]), color=GREY_B, stroke_width=2))
            g.add(Dot(c + R * np.array([np.cos(th - PI / 2), np.sin(th - PI / 2), 0]), color=C3, radius=0.11))
            return g

        wh = always_redraw(wheel)
        self.play(Create(fl), FadeIn(wh), run_time=0.8)
        rim = lambda: wh[-1].get_center()
        path = TracedPath(rim, stroke_color=C3, stroke_width=3)
        self.add(path)
        circ = 2 * PI * R
        self.caption("One turn moves it one circumference: v = ωR.", wait=0.2)
        self.play(s.animate.set_value(circ), run_time=3.0, rate_func=linear)
        brace = DoubleArrow([x0, gy - 0.55, 0], [x0 + circ, gy - 0.55, 0], buff=0, color=GREY_A, stroke_width=2, tip_length=0.15)
        bl = T("2πR", 24, GREY_A).next_to(brace, DOWN, buff=0.08)
        self.play(FadeIn(brace), FadeIn(bl))
        self.caption("R = 0.5 m, ω = 4 rad/s → center moves 2 m/s.", wait=1.4)
        c = np.array([x0 + circ, gy + R, 0])
        k = 0.75
        vt = vec(c + UP * R, c + UP * R + RIGHT * 4 * k, HI, "4 m/s", SMALL, label_dir=RIGHT)
        vc = vec(c, c + RIGHT * 2 * k, C2, "2 m/s", SMALL, label_dir=RIGHT)
        vb = VGroup(Dot(c + DOWN * R, color=C4, radius=0.12), T("0", SMALL, C4).next_to(c + DOWN * R, LEFT, buff=0.2))
        self.play(GrowArrow(vc[0]), FadeIn(vc[1]))
        self.play(GrowArrow(vt[0]), FadeIn(vt[1]), FadeIn(vb))
        self.caption("Top: 2 + 2 = 4 m/s. Bottom: 2 − 2 = 0.", wait=1.8)
        self.caption("The contact point is at rest for an instant.", wait=1.4)
        self.play(FadeOut(VGroup(vt, vc, vb)), run_time=0.4)
        self.play(s.animate.set_value(circ + 3.0), run_time=1.5, rate_func=linear)
        self.caption("The rim dot traces a cycloid, stopping at the ground.", wait=1.4)
        self.ending("Does your object roll without slipping, so v = ωR?")
