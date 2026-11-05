import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-collisions-elastic-inelastic",
    "title": "Elastic and inelastic collisions: momentum always, kinetic energy sometimes",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 4: Linear Momentum",
    "ced_topics": ["4.3", "4.4"],
    "concept": "In every collision with no outside net force the total momentum is conserved; in an elastic collision kinetic energy is also conserved, while in an inelastic one some is turned into other forms, the most when the objects stick",
    "description": "Two runs with a 1 kg cart at 4 m/s hitting an identical cart at rest. Elastic (top track): the first cart stops and the second leaves at 4 m/s; momentum 4 → 4 kg·m/s and kinetic energy 8 → 8 J. Perfectly inelastic (bottom track): the carts stick and move together at 2 m/s; momentum is still 4 kg·m/s but kinetic energy drops from 8 J to 4 J.",
    "tags": ["elastic collision", "inelastic collision", "perfectly inelastic", "conservation of momentum", "kinetic energy lost", "carts stick together", "momentum before and after", "collision types", "totally inelastic"],
    "aliases": ["what is the difference between elastic and inelastic collisions", "is kinetic energy conserved in a collision", "carts stick together what is the final speed"],
    "example": "1 kg at 4 m/s hits 1 kg at rest: elastic → 0 and 4 m/s (K 8 J → 8 J); sticky → both 2 m/s (K 8 J → 4 J); p = 4 kg·m/s both times",
}


class MechCollisionsElasticInelastic(BoardScene):
    def construct(self):
        self.title("Two kinds of collision")
        L, Rr = -6.2, 1.6
        rows = [1.0, -1.6]
        names = [T("elastic", SMALL, C2), T("perfectly inelastic (stick)", SMALL, C3)]
        tracks = VGroup()
        for y, n in zip(rows, names):
            tracks.add(Line([L, y - 0.35, 0], [Rr, y - 0.35, 0], color=GREY_B, stroke_width=3))
            n.move_to([L, y + 0.85, 0], aligned_edge=LEFT)
        self.play(Create(tracks), FadeIn(VGroup(*names)), run_time=0.8)

        def carts(y):
            a = block(1.0, 0.7, "A", C1).move_to([-5.3, y, 0])
            b = block(1.0, 0.7, "B", C4).move_to([-1.7, y, 0])
            return a, b

        a1, b1 = carts(rows[0])
        a2, b2 = carts(rows[1])
        self.play(FadeIn(VGroup(a1, b1, a2, b2)))
        info = side_panel(T("1 kg each", SMALL), T("A at 4 m/s, B at rest", SMALL), T("p = 4 kg·m/s", SMALL, HI),
                          T("K = ½(1)(4²) = 8 J", SMALL, HI), center_x=4.5, width=3.9, top=2.6, buff=0.2)
        self.play(Write(info), run_time=1.2)
        self.caption("Momentum before: 1 × 4 = 4 kg·m/s.", wait=0.6)
        gap = b1.get_left()[0] - a1.get_right()[0]
        self.play(a1.animate.shift(RIGHT * gap), run_time=0.9, rate_func=linear)
        self.play(b1.animate.shift(RIGHT * 2.6), run_time=0.9, rate_func=linear)
        out1 = T("A: 0, B: 4 m/s  →  K = 8 J", SMALL, C2).move_to([-2.3, rows[0] - 0.85, 0])
        self.play(FadeIn(out1))
        self.caption("Elastic: A stops, B takes all 4 m/s.", wait=1.4)
        self.play(a2.animate.shift(RIGHT * gap), run_time=0.9, rate_func=linear)
        pair = VGroup(a2, b2)
        self.play(pair.animate.shift(RIGHT * 1.3), run_time=0.9, rate_func=linear)
        out2 = T("both 2 m/s  →  K = ½(2)(2²) = 4 J", SMALL, C3).move_to([-2.3, rows[1] - 0.85, 0])
        self.play(FadeIn(out2))
        self.caption("Stick: (1 + 1) v = 4, so v = 2 m/s.", wait=1.4)
        box1 = SurroundingRectangle(out2, color=C3, buff=0.1)
        self.play(Create(box1))
        self.caption("Momentum stays 4 both times; K only when elastic.", wait=1.8)
        self.caption("The lost 4 J went to heat, sound and dents.", wait=1.4)
        self.ending("Do your objects bounce apart or stick together?")
