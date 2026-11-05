import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-electric-field-lines",
    "title": "Electric field lines and the force on a test charge",
    "courses": ["AP Physics 2"],
    "unit": "Phys 10: Electric Force, Field, and Potential",
    "ced_topics": ["10.3"],
    "concept": "The electric field E = F/q is the force per unit charge on a small positive test charge; field lines leave positive charges, end on negative ones, are tangent to E and crowd together where E is strong",
    "description": "Field lines grow out of a + charge and curve into an equal − charge. A small + test charge travels along one line with its force arrow always tangent to the line, longer where lines crowd near the charges and shorter in the sparse middle. Then the test charge is made negative and its force arrow flips to point against the field.",
    "tags": ["electric field", "field lines", "test charge", "E = F/q", "electric dipole", "direction of electric field", "field strength line density", "force on negative charge", "N/C", "field around charges"],
    "aliases": ["which way do electric field lines point", "what does the electric field mean", "how is force related to electric field"],
    "example": "equal + and − charges (a dipole) with a small test charge",
}

QS = [(np.array([-2.2, 0.1, 0]), 1.0), (np.array([2.2, 0.1, 0]), -1.0)]


def efield(p):
    e = np.zeros(3)
    for c, q in QS:
        d = p - c
        e += q * d / max(np.linalg.norm(d), 0.05) ** 3
    return e


def trace(start):
    pts, p = [start], np.array(start, dtype=float)
    for _ in range(900):
        e = efield(p)
        p = p + 0.03 * e / np.linalg.norm(e)
        if not (-6.6 < p[0] < 6.6 and -2.6 < p[1] < 2.8):
            break
        pts.append(p.copy())
        if np.linalg.norm(p - QS[1][0]) < 0.3:
            break
    return pts


class P2ElectricFieldLines(BoardScene):
    def construct(self):
        self.title("Electric field lines")
        charges = VGroup()
        for c, q in QS:
            col = C3 if q > 0 else C1
            ci = Circle(radius=0.3, color=col, stroke_width=3).set_fill(col, 0.6).move_to(c)
            charges.add(VGroup(ci, T("+" if q > 0 else "−", MID).move_to(ci)))
        self.play(FadeIn(charges), run_time=0.6)
        lines = VGroup()
        for k in range(12):
            a = (k + 0.5) * TAU / 12
            pts = trace(QS[0][0] + 0.32 * np.array([np.cos(a), np.sin(a), 0]))
            lines.add(VMobject(color=GREY_B, stroke_width=2.5).set_points_smoothly(pts[::3] + [pts[-1]]))
        self.play(LaggedStart(*[Create(l) for l in lines], lag_ratio=0.08), run_time=2.0)
        self.caption("Field lines start on + and end on −.", wait=1.2)
        path = lines[1]
        t = ValueTracker(0.08)
        qsign = ValueTracker(1)

        def tc():
            p = path.point_from_proportion(t.get_value())
            col = HI if qsign.get_value() > 0 else C4
            d = Circle(radius=0.14, color=col, stroke_width=2).set_fill(col, 1).move_to(p)
            e = efield(p)
            mag = np.linalg.norm(e)
            L = np.clip(1.6 * mag, 0.45, 1.3)
            ar = Arrow(p, p + qsign.get_value() * L * e / mag, buff=0, color=col, stroke_width=6,
                       max_tip_length_to_length_ratio=0.3)
            return VGroup(ar, d)
        test = always_redraw(tc)
        self.play(FadeIn(test))
        self.caption("A small + test charge is pushed along the line.", wait=0.4)
        self.play(t.animate.set_value(0.5), run_time=2.5, rate_func=linear)
        self.caption("Sparse lines: weak field, small force.", wait=0.4)
        self.play(t.animate.set_value(0.8), run_time=2.0, rate_func=linear)
        self.caption("Crowded lines: strong field, big force.", color=HI, wait=0.8)
        self.play(t.animate.set_value(0.35), run_time=1.0)
        self.play(qsign.animate.set_value(-1), run_time=0.6)
        self.caption("A negative charge is pushed against the field.", color=C4, wait=1.2)
        eq = T("E = F / q   (N/C)", MID, HI).move_to([0, 2.45, 0])
        bg = BackgroundRectangle(eq, color=BOARD, fill_opacity=0.9, buff=0.1)
        self.play(FadeIn(bg), Write(eq))
        self.caption("E is the force per coulomb on a + test charge.", wait=1.4)
        self.ending("Which way would a + charge be pushed at your point?")
