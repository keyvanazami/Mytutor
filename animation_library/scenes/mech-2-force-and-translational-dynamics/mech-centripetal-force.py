import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-centripetal-force",
    "title": "Circular motion: the net force points to the center",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 2: Force and Translational Dynamics",
    "ced_topics": ["2.9"],
    "concept": "An object moving in a circle at constant speed has velocity tangent to the circle and an acceleration v²/r toward the center, so the net force on it must point to the center with size mv²/r",
    "description": "Seen from above, a 0.5 kg ball on a string goes round a 0.8 m circle at 4 m/s. The velocity arrow stays tangent and the tension arrow always points to the center as the ball turns; the panel works out a = v²/r = 20 m/s² and T = ma = 10 N. Then the string is cut and the ball flies off in a straight line along the tangent, not outward.",
    "tags": ["centripetal force", "centripetal acceleration", "uniform circular motion", "v squared over r", "tension in a string", "tangent velocity", "net force toward center", "no centrifugal force", "circular motion"],
    "aliases": ["which way does the force point in circular motion", "what happens if the string breaks", "how do I find the tension for a ball swung in a circle"],
    "example": "m = 0.5 kg, v = 4 m/s, r = 0.8 m: a = 20 m/s², T = 10 N",
}


class MechCentripetalForce(BoardScene):
    def construct(self):
        self.title("Moving in a circle")
        O = np.array([-2.6, -0.1, 0])
        R = 2.1
        circ = DashedCircle(radius=R, color=GREY_B, stroke_width=2).move_to(O) if "DashedCircle" in globals() else \
            DashedVMobject(Circle(radius=R, color=GREY_B, stroke_width=2).move_to(O), num_dashes=40)
        hub = Dot(O, color=GREY_A, radius=0.08)
        ang = ValueTracker(-PI / 2)

        def pos():
            a = ang.get_value()
            return O + R * np.array([np.cos(a), np.sin(a), 0])

        def tang():
            a = ang.get_value()
            return np.array([-np.sin(a), np.cos(a), 0])

        string = always_redraw(lambda: Line(O, pos(), color=GREY_A, stroke_width=2))
        ball = always_redraw(lambda: Dot(pos(), color=C1, radius=0.16))
        v = always_redraw(lambda: vec(pos(), pos() + tang() * 1.5, C2, stroke_width=6))
        Tn = always_redraw(lambda: vec(pos(), pos() + (O - pos()) * 0.55, C3, stroke_width=6))
        self.play(Create(circ), FadeIn(hub), FadeIn(string), FadeIn(ball), run_time=1.0)
        self.add(v)
        legend = side_panel(T("v (tangent)", SMALL, C2), T("T (to the center)", SMALL, C3),
                            center_x=4.4, width=4.2, top=2.6, buff=0.25)
        self.play(FadeIn(legend[0]))
        self.caption("Velocity is tangent to the circle.", wait=0.2)
        self.play(ang.animate.set_value(PI / 2), run_time=2.0, rate_func=linear)
        self.add(Tn)
        self.play(FadeIn(legend[1]))
        self.caption("The net force (here tension) points to the center.", wait=0.2)
        self.play(ang.animate.set_value(2 * PI), run_time=2.6, rate_func=linear)
        panel = side_panel(T("a = v² / r = 4² / 0.8", SMALL), T("= 20 m/s² inward", SMALL, HI),
                           T("T = m a = 0.5 × 20", SMALL), T("= 10 N", SMALL, HI),
                           center_x=4.4, width=4.2, top=1.2, buff=0.3)
        self.play(Write(panel), run_time=1.4)
        self.caption("ΣF = m v² / r: 0.5 kg at 4 m/s on 0.8 m → 10 N.", wait=1.4)
        self.play(ang.animate.set_value(2 * PI + PI / 2), run_time=1.2, rate_func=linear)
        p, t = pos(), tang()
        self.remove(string, Tn, v, ball)
        fly = Dot(p, color=C1, radius=0.16)
        va = vec(p, p + t * 1.5, C2, stroke_width=6)
        self.add(fly, va)
        cut = T("cut!", SMALL, C4).next_to(O, RIGHT, buff=0.2)
        self.play(FadeIn(cut), run_time=0.4)
        self.play(VGroup(fly, va).animate.shift(t * 2.3), run_time=1.2, rate_func=linear)
        self.caption("Cut the string: it leaves along the tangent.", wait=1.6)
        self.ending("What force points to the center in your problem?")
