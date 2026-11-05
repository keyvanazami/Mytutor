import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-newtons-second-law",
    "title": "Free-body diagrams and Newton's second law",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 2: Force and Translational Dynamics",
    "ced_topics": ["2.2", "2.5"],
    "concept": "Draw every force on the object, add them as vectors to get the net force, and the acceleration is the net force divided by the mass, in the direction of the net force",
    "description": "A 5 kg crate on a floor is pulled right with 30 N while 10 N of friction acts left. The free-body diagram grows one arrow at a time (weight 50 N, normal 50 N, pull, friction); the vertical pair cancels, the horizontal arrows combine into a 20 N net force, and the crate speeds up at 20/5 = 4 m/s² with a growing velocity arrow.",
    "tags": ["free-body diagram", "Newton's second law", "net force", "F = ma", "sum of forces", "normal force", "friction force", "weight mg", "acceleration from forces", "force diagram"],
    "aliases": ["how do I draw a free body diagram", "how do I find acceleration from forces", "what is net force"],
    "example": "5 kg crate, 30 N pull right, 10 N friction left, g = 10 m/s²: ΣF = 20 N, a = 4 m/s²",
}


class MechNewtonsSecondLaw(BoardScene):
    def construct(self):
        self.title("Free-body diagram → ΣF = ma")
        fl = ground(8.0, y=-0.5).shift(LEFT * 2.2)
        crate = block(1.6, 1.0, "5 kg", C1)
        crate.move_to([-2.6, 0.0, 0])
        self.play(Create(fl), FadeIn(crate), run_time=0.8)
        c = crate.get_center()
        s = 0.04  # screen units per newton
        W = vec(c, c + DOWN * 50 * s, C4, "mg = 50 N", SMALL, label_dir=RIGHT)
        N = vec(c, c + UP * 50 * s, C2, "N = 50 N", SMALL, label_dir=LEFT)
        P = vec(c + RIGHT * 0.8, c + RIGHT * (0.8 + 30 * s), C3, "30 N", SMALL, label_dir=UP)
        f = vec(c + LEFT * 0.8, c + LEFT * (0.8 + 10 * s), HI, "f = 10 N", SMALL, label_dir=LEFT)
        self.caption("Draw every force acting on the crate.", wait=0.2)
        for a in (W, N, P, f):
            self.play(GrowArrow(a[0]), FadeIn(a[1]), run_time=0.7)
        self.wait(0.6)
        self.play(Indicate(VGroup(W, N), color=WHITE), run_time=1.0)
        self.caption("Up and down balance: no vertical acceleration.", wait=1.4)
        net = vec(c + DOWN * 2.3 + LEFT * 0.4, c + DOWN * 2.3 + LEFT * 0.4 + RIGHT * 20 * s * 2, HI,
                  "ΣF = 30 − 10 = 20 N", SMALL, label_dir=RIGHT)
        self.play(TransformFromCopy(VGroup(P[0], f[0]), net[0]), FadeIn(net[1]), run_time=1.2)
        self.caption("Add the horizontal forces: net 20 N right.", wait=1.4)
        panel = side_panel(T("a = ΣF / m", MID, HI), T("= 20 N / 5 kg", MID), T("= 4 m/s²  →", MID, HI),
                           center_x=4.4, width=4.0, top=2.2)
        self.play(Write(panel), run_time=1.2)
        self.caption("a = ΣF / m = 4 m/s², the way ΣF points.", wait=0.5)
        fbd = VGroup(crate, W, N, P, f)
        vel = always_redraw(lambda: vec(crate.get_center() + UP * 2.45 + LEFT * 0.6,
                                        crate.get_center() + UP * 2.45 + LEFT * 0.6 + RIGHT * (0.05 + 0.7 * (crate.get_center()[0] + 2.6)),
                                        C1, "v", SMALL, label_dir=LEFT))
        self.add(vel)
        self.play(fbd.animate.shift(RIGHT * 2.2), run_time=2.0, rate_func=rate_functions.ease_in_quad)
        self.caption("It speeds up as long as the net force acts.", wait=1.4)
        self.ending("What is the net force on your object?")
