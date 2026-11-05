import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-faraday-lenz",
    "title": "Faraday's law and Lenz's law with a moving magnet",
    "courses": ["AP Physics 2"],
    "unit": "Phys 12: Magnetism and Electromagnetism",
    "ced_topics": ["12.4"],
    "concept": "A changing magnetic flux through a loop induces an emf ε = −N ΔΦ/Δt; the induced current flows so that its own magnetic field opposes the change in flux (Lenz's law), and no current flows while the flux is constant",
    "description": "A bar magnet's N pole is pushed toward a wire loop: the magnet's field arrow in the loop grows (flux increasing), a meter needle swings, and an induced field arrow points back toward the magnet while a small view from the magnet shows a counterclockwise current. When the magnet stops, the flux is constant and the needle returns to zero. When it is pulled away the flux shrinks, the needle swings the other way, the induced field points along the magnet's field and the current turns clockwise. A panel shows ε = −N ΔΦ/Δt, e.g. 0.02 Wb in 0.1 s gives 0.2 V.",
    "tags": ["Faraday's law", "Lenz's law", "electromagnetic induction", "magnetic flux", "induced emf", "induced current direction", "moving magnet and coil", "changing flux", "emf = −N ΔΦ/Δt", "opposes the change"],
    "aliases": ["which way does the induced current flow", "why is there no current when the magnet stops", "what does Lenz's law mean"],
    "example": "N pole pushed toward a single loop; ΔΦ = 0.02 Wb in 0.1 s gives 0.2 V",
}

LX = 0.9


def flux(xm):
    d = max(LX - xm, 0.1)
    return 1 / (1 + (d / 1.6) ** 2) ** 1.5 / 0.354


class P2FaradayLenz(BoardScene):
    def construct(self):
        self.title("Faraday's law and Lenz's law")
        xm = ValueTracker(-4.3)  # x of the N face
        emf = ValueTracker(0.0)
        state = {"prev": flux(-4.3)}

        def upd(m, dt):
            f = flux(xm.get_value())
            if dt > 0:
                raw = (f - state["prev"]) / dt
                m.set_value(0.6 * m.get_value() + 0.4 * raw)
            state["prev"] = f
        emf.add_updater(upd)
        self.add(emf)
        magnet = always_redraw(lambda: VGroup(
            Rectangle(width=1.0, height=0.8, stroke_width=0).set_fill(C1, 0.9).move_to([xm.get_value() - 1.5, 0, 0]),
            Rectangle(width=1.0, height=0.8, stroke_width=0).set_fill(RED_D, 0.9).move_to([xm.get_value() - 0.5, 0, 0]),
            T("S", SMALL).move_to([xm.get_value() - 1.5, 0, 0]), T("N", SMALL).move_to([xm.get_value() - 0.5, 0, 0])))
        back = Arc(radius=1.0, start_angle=PI / 2, angle=PI, color=C4, stroke_width=5).stretch(0.3, 0).move_to([LX - 0.15, 0, 0])
        front = Arc(radius=1.0, start_angle=-PI / 2, angle=PI, color=C4, stroke_width=5).stretch(0.3, 0).move_to([LX + 0.15, 0, 0])
        loop_l = T("loop", SMALL, C4).move_to([LX, 1.35, 0])
        self.play(FadeIn(magnet), Create(back), Create(front), FadeIn(loop_l), run_time=0.8)

        def barrows():
            f = flux(xm.get_value())
            g = VGroup()
            L = 1.4 * f
            if L > 0.05:
                g.add(Arrow([LX - 0.4, 0.3, 0], [LX - 0.4 + L, 0.3, 0], buff=0, color=C1, stroke_width=5,
                            max_tip_length_to_length_ratio=0.3))
            e = emf.get_value()
            Li = float(np.clip(abs(e) * 1.6, 0, 1.3))
            if Li > 0.08:
                s = -np.sign(e)
                st = LX + (0.6 if s < 0 else -0.4)
                g.add(Arrow([st, -0.3, 0], [st + s * Li, -0.3, 0], buff=0, color=C3, stroke_width=5,
                            max_tip_length_to_length_ratio=0.3))
            return g
        ba = always_redraw(barrows)
        key = VGroup(T("B magnet", 22, C1), T("B induced", 22, C3)).arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to([LX + 0.1, -1.75, 0])
        # meter
        mc = np.array([4.6, 1.0, 0])
        dial = VGroup(Arc(radius=1.2, start_angle=PI / 6, angle=2 * PI / 3, color=GREY_A, stroke_width=3).move_arc_center_to(mc),
                      T("0", 20, GREY_A).move_to(mc + UP * 1.45), T("current", 22, GREY_A).move_to(mc + DOWN * 0.35))
        nee = always_redraw(lambda: Line(mc, mc + 1.1 * np.array([np.cos(PI / 2 - float(np.clip(emf.get_value() * 1.2, -1, 1)) * PI / 3),
                                                                  np.sin(PI / 2 - float(np.clip(emf.get_value() * 1.2, -1, 1)) * PI / 3), 0]),
                                         color=HI, stroke_width=5))
        ic = np.array([4.6, -1.35, 0])

        def inset():
            e = emf.get_value()
            g = VGroup(Circle(radius=0.55, color=C4, stroke_width=3).move_to(ic))
            if abs(e) > 0.08:
                ccw = e > 0
                arc = Arc(radius=0.55, start_angle=-PI / 3 if ccw else PI / 3, angle=(1 if ccw else -1) * 2 * PI / 3,
                          color=HI, stroke_width=6).move_arc_center_to(ic).add_tip(tip_length=0.2)
                g.add(arc, T("CCW" if ccw else "CW", 22, HI).move_to(ic))
            return g
        ins = always_redraw(inset)
        il = T("seen from magnet", 20, GREY_A).move_to(ic + DOWN * 0.85)
        self.play(FadeIn(dial), FadeIn(nee), FadeIn(ins), FadeIn(il), FadeIn(ba), FadeIn(key), run_time=0.8)
        vel = {"v": 0.0}
        xm.add_updater(lambda m, dt: m.set_value(float(np.clip(m.get_value() + vel["v"] * dt, -4.3, -0.4))))
        self.add(xm)
        vel["v"] = 0.65
        self.caption("Push the N pole toward the loop: flux grows.", wait=1.3)
        self.caption("Changing flux induces a current: ε = −N ΔΦ/Δt.", wait=1.4)
        self.caption("Lenz: induced B points back, opposing the rise.", color=C3, wait=1.6)
        vel["v"] = 0.0
        self.caption("Magnet stops: flux constant, no current.", wait=1.2)
        vel["v"] = -0.7
        self.caption("Pull it away: flux falls, current reverses.", color=HI, wait=1.4)
        self.caption("Now induced B points with B, opposing the drop.", color=C3, wait=1.5)
        vel["v"] = 0.0
        self.caption("Example: ΔΦ = 0.02 Wb in 0.1 s gives 0.2 V.", wait=1.2)
        self.ending("Is the flux through your loop growing or shrinking?")
