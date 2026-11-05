import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-thermal-equilibrium-entropy",
    "title": "Heat flows hot to cold until equilibrium (entropy increases)",
    "courses": ["AP Physics 2"],
    "unit": "Phys 9: Thermodynamics",
    "ced_topics": ["9.3", "9.6"],
    "concept": "When two systems touch, collisions transfer energy from the higher-temperature system to the lower one until their temperatures are equal; this spontaneous process never runs backward because the total entropy of an isolated system increases",
    "description": "Fast molecules (hot, 400 K) on the left and slow molecules (cold, 200 K) on the right are separated by a conducting wall. Energy passes through the wall as heat Q, the left molecules slow and the right ones speed up, and two thermometer bars meet at 300 K. Then the reverse process is crossed out: heat never flows cold to hot on its own, because the total entropy would decrease.",
    "tags": ["thermal equilibrium", "heat transfer", "heat flows hot to cold", "entropy", "second law of thermodynamics", "irreversible process", "temperature and kinetic energy", "zeroth law", "conduction between objects", "spontaneous process"],
    "aliases": ["why does heat flow from hot to cold", "what is entropy", "what is thermal equilibrium"],
    "example": "two equal gas samples at 400 K and 200 K reach 300 K",
}


class P2ThermalEquilibriumEntropy(BoardScene):
    def construct(self):
        self.title("Heat flow and entropy")
        B, Tp = -1.9, 2.1
        boxes = [(-6.2, -2.4), (-2.4, 1.4)]
        rects = VGroup(*[Rectangle(width=r - l, height=Tp - B, color=GREY_A, stroke_width=4).move_to([(l + r) / 2, (B + Tp) / 2, 0]) for l, r in boxes])
        wall = Line([-2.4, B, 0], [-2.4, Tp, 0], color=C3, stroke_width=8)
        self.play(Create(rects), run_time=0.7)
        TL, TR = ValueTracker(400), ValueTracker(200)
        rng = np.random.default_rng(7)
        groups = []
        for (l, r), tv, col in [(boxes[0], TL, C3), (boxes[1], TR, C1)]:
            g = VGroup()
            for _ in range(13):
                d = Dot([rng.uniform(l + 0.3, r - 0.3), rng.uniform(B + 0.3, Tp - 0.3), 0], radius=0.09, color=col)
                a = rng.uniform(0, TAU)
                d.dirv = np.array([np.cos(a), np.sin(a), 0])
                g.add(d)

            def mv(m, dt, l=l, r=r, tv=tv):
                s = 0.12 * np.sqrt(tv.get_value())
                for d in m:
                    p = d.get_center() + d.dirv * s * dt
                    if p[0] < l + 0.1 or p[0] > r - 0.1:
                        d.dirv[0] *= -1
                    if p[1] < B + 0.1 or p[1] > Tp - 0.1:
                        d.dirv[1] *= -1
                    p[0] = np.clip(p[0], l + 0.1, r - 0.1)
                    p[1] = np.clip(p[1], B + 0.1, Tp - 0.1)
                    d.move_to(p)
            g.add_updater(mv)
            groups.append(g)
            self.add(g)
        hot = T("hot", SMALL, C3).next_to(rects[0], DOWN, buff=0.15)
        cold = T("cold", SMALL, C1).next_to(rects[1], DOWN, buff=0.15)
        # thermometer bars
        base = -1.9
        def bar(tv, x, col):
            return always_redraw(lambda: Rectangle(width=0.45, height=tv.get_value() / 400 * 3.2, stroke_width=0,
                                                   fill_color=col, fill_opacity=0.85).move_to([x, base, 0], aligned_edge=DOWN))
        bL, bR = bar(TL, 3.0, C3), bar(TR, 4.6, C1)
        lL = always_redraw(lambda: T(f"{TL.get_value():.0f} K", SMALL, C3).move_to([3.0, base - 0.35, 0]))
        lR = always_redraw(lambda: T(f"{TR.get_value():.0f} K", SMALL, C1).move_to([4.6, base - 0.35, 0]))
        self.play(FadeIn(hot), FadeIn(cold), FadeIn(bL), FadeIn(bR), FadeIn(lL), FadeIn(lR), run_time=0.8)
        self.caption("Left: fast molecules, 400 K. Right: slow, 200 K.", wait=1.4)
        q = vec([-3.6, 2.5, 0], [-1.2, 2.5, 0], color=HI, label="Q", label_dir=RIGHT)
        self.play(Create(wall), GrowArrow(q[0]), FadeIn(q[1]))
        self.caption("Collisions at the wall pass energy to the right.", wait=0.3)
        self.play(TL.animate.set_value(300), TR.animate.set_value(300), run_time=3.5)
        self.caption("Equal temperatures: thermal equilibrium.", color=C2, wait=1.4)
        rev = vec([-1.2, 2.5, 0], [-3.6, 2.5, 0], color=GREY_B, label="Q", label_dir=LEFT)
        self.play(FadeOut(q), run_time=0.4)
        self.play(GrowArrow(rev[0]), FadeIn(rev[1]))
        x = Cross(rev[0], stroke_color=RED, stroke_width=6, scale_factor=0.6)
        self.play(Create(x))
        self.caption("Never cold to hot by itself: entropy would drop.", wait=1.6)
        self.caption("Isolated system: total entropy only increases.", color=HI, wait=1.6)
        self.ending("Which object is hotter in your problem? Heat goes from it.")
