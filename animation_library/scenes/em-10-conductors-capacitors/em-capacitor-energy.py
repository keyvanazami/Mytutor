import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-capacitor-energy",
    "title": "Energy stored in a capacitor as the area under V versus q",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 10: Conductors and Capacitors",
    "ced_topics": ["10.3"],
    "concept": "Charging a capacitor means moving each bit of charge dq across the voltage V = q/C already there, so the stored energy is ∫V dq = ½QV = ½CV² = Q²/2C, the area of the triangle under V(q)",
    "description": "Bits of charge are carried one by one from the bottom plate to the top plate of a 2 μF capacitor. Each trip adds a thin strip of height V = q/C to a V-versus-q graph, so the strips grow taller as charge builds; at 12 μC and 6 V the strips fill the triangle under the line, whose area ½QV = 36 μJ is the stored energy.",
    "tags": ["energy stored in a capacitor", "U = 1/2 QV", "U = 1/2 C V^2", "area under V versus q graph", "work to charge a capacitor", "dW = V dq", "integral of V dq", "capacitor charging work", "potential energy capacitor"],
    "aliases": ["why is capacitor energy one half QV", "where does the one half come from", "how much energy is stored in a capacitor"],
    "example": "C = 2 μF charged to 6 V: Q = 12 μC, U = ½(12 μC)(6 V) = 36 μJ",
}


class EmCapacitorEnergy(BoardScene):
    def construct(self):
        self.title("Energy stored in a capacitor")
        cx = -5.0
        top = Rectangle(width=2.0, height=0.14, stroke_width=0, fill_color=GREY_A, fill_opacity=1).move_to([cx, 1.2, 0])
        bot = top.copy().move_to([cx, -1.2, 0])
        clab = T("C = 2 μF", SMALL, GREY_A).move_to([cx, 2.2, 0])
        self.play(FadeIn(top), FadeIn(bot), Write(clab))
        ax, ex = board_axes((0, 12, 2), (0, 6, 2), x_len=6.6, y_len=3.6, x_label="q (μC)", y_label="V (V)", size=20)
        VGroup(ax, ex).move_to([2.2, -0.5, 0])
        self.play(Create(ax), FadeIn(ex), run_time=0.8)
        line = ax.plot(lambda q: q / 2, x_range=[0, 12], color=C1, stroke_width=4)
        self.play(Create(line))
        self.caption("V = q / C grows as charge builds up.", color=C1, wait=0.8)
        strips = VGroup()
        pos = VGroup()
        self.caption("Each dq is pushed across the V already there.", wait=0.2)
        for k in range(6):
            q0 = 2 * k
            d = VGroup(Circle(radius=0.15, color=C3, fill_opacity=0.9), T("+", 20, BOARD)).move_to([cx - 0.75 + 0.3 * k, -0.9, 0])
            self.add(d)
            st = Rectangle(width=ax.c2p(2, 0)[0] - ax.c2p(0, 0)[0], height=max(ax.c2p(0, (q0 + 1) / 2)[1] - ax.c2p(0, 0)[1], 0.01),
                           stroke_color=BOARD, stroke_width=2, fill_color=C3, fill_opacity=0.6)
            st.move_to(ax.c2p(q0 + 1, 0), aligned_edge=DOWN)
            self.play(d.animate.move_to([cx - 0.75 + 0.3 * k, 1.5, 0]), FadeIn(st, shift=UP * 0.2), run_time=0.55)
            strips.add(st)
            pos.add(d)
        neg = VGroup(*[T("−", SMALL, C1).move_to([cx - 0.75 + 0.3 * k, -1.55, 0]) for k in range(6)])
        self.play(FadeIn(neg))
        self.caption("Each strip is dW = V dq: later charges cost more.", color=C3, wait=1.0)
        tri = Polygon(ax.c2p(0, 0), ax.c2p(12, 0), ax.c2p(12, 6), stroke_width=0, fill_color=HI, fill_opacity=0.55)
        self.play(ReplacementTransform(strips, tri), run_time=1.2)
        res = VGroup(T("U = ∫ V dq = ½ Q V", SMALL, HI), T("= ½ (12 μC)(6 V) = 36 μJ", SMALL, HI)).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        res.move_to([3.0, 2.3, 0])
        self.play(Write(res))
        self.caption("Total work = triangle area = ½ Q V.", color=HI, wait=1.2)
        self.caption("Same thing: ½ C V² = Q² / 2C.", wait=1.4)
        self.ending("Which two of Q, V, C does your problem give you?")
