import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-titration-curve",
    "title": "Weak acid titration curve: half-equivalence and equivalence",
    "courses": ["AP Chemistry"],
    "unit": "Chem 8: Acids and Bases",
    "ced_topics": ["8.5", "8.7"],
    "concept": "Titrating a weak acid with a strong base gives a buffer region where pH rises slowly; at the half-equivalence point [HA] = [A⁻] so pH = pKa, and at equivalence only A⁻ remains so the pH is above 7",
    "description": "A dot traces the pH curve as 0.100 M NaOH is added to 25.0 mL of 0.100 M acetic acid: it starts at pH 2.88, climbs slowly through the shaded buffer region, passes the half-equivalence point at 12.5 mL where pH = pKa = 4.74, rises steeply at the equivalence point 25.0 mL (pH 8.72) and levels off near 12.",
    "tags": ["titration curve", "weak acid strong base", "half-equivalence point", "pH = pKa", "equivalence point", "buffer region", "acetic acid titration", "pH above 7 at equivalence", "indicator choice", "pKa from graph"],
    "aliases": ["how to find pKa from a titration curve", "why is the equivalence point above 7", "what is the half equivalence point"],
    "example": "25.0 mL 0.100 M CH₃COOH + 0.100 M NaOH: start pH 2.88, half-eq 12.5 mL pH 4.74, eq 25.0 mL pH 8.72",
}

KA, CA, VA, CB = 1.8e-5, 0.100, 25.0, 0.100


def ph(vb):
    """Exact charge balance: Na + H = OH + A, solved by bisection on log[H]."""
    tot = VA + vb
    ca, na = CA * VA / tot, CB * vb / tot
    lo, hi = -14.5, 0.0
    for _ in range(60):
        m = (lo + hi) / 2
        h = 10 ** m
        f = na + h - 1e-14 / h - ca * KA / (KA + h)
        if f > 0:
            hi = m
        else:
            lo = m
    return -(lo + hi) / 2


class ChemTitrationCurve(BoardScene):
    def construct(self):
        self.title("Weak acid titration curve")
        ax, ex = board_axes((0, 50, 10), (0, 14, 2), x_len=7.4, y_len=4.9, x_label="mL NaOH", y_label="pH", size=20)
        VGroup(ax, ex).shift(np.array([-6.1, -2.2, 0]) - ax.c2p(0, 0))
        self.play(Create(ax), FadeIn(ex), run_time=0.9)
        v = ValueTracker(0.0)
        curve = always_redraw(lambda: ax.plot(ph, x_range=[0, max(v.get_value(), 0.05), 0.1], color=C1, stroke_width=4))
        dot = always_redraw(lambda: Dot(ax.c2p(v.get_value(), ph(v.get_value())), radius=0.1, color=HI))
        self.add(curve, dot)
        self.caption("Add 0.100 M NaOH to 25.0 mL of 0.100 M acetic acid.", wait=0.4)
        shade = Rectangle(width=ax.c2p(22, 0)[0] - ax.c2p(3, 0)[0], height=ax.c2p(0, 14)[1] - ax.c2p(0, 0)[1],
                          stroke_width=0, fill_color=C2, fill_opacity=0.12)
        shade.move_to([(ax.c2p(3, 0)[0] + ax.c2p(22, 0)[0]) / 2, (ax.c2p(0, 0)[1] + ax.c2p(0, 14)[1]) / 2, 0])
        bl = T("buffer region", 26, C2).move_to(ax.c2p(12.5, 10.5))
        self.play(v.animate.set_value(12.5), FadeIn(shade), FadeIn(bl), run_time=2.0, rate_func=linear)
        g1 = dashed_to_axes(ax, 12.5, 4.74)
        p1 = T("½ eq: pH = pKa = 4.74", 26, HI).next_to(ax.c2p(12.5, 4.74), DR, buff=0.12).shift(DOWN * 0.4)
        self.play(Create(g1), FadeIn(p1))
        self.caption("Half-equivalence: [HA] = [A⁻], so pH = pKa.", wait=1.0)
        self.play(v.animate.set_value(25.0), run_time=2.0, rate_func=linear)
        g2 = dashed_to_axes(ax, 25.0, 8.72)
        p2 = T("equivalence: 25.0 mL, pH 8.72", 26, C3).next_to(ax.c2p(25, 8.72), RIGHT, buff=0.2)
        self.play(Create(g2), FadeIn(p2))
        self.caption("Equivalence: only A⁻ left, a weak base: pH > 7.", wait=1.0)
        self.play(v.animate.set_value(50.0), run_time=1.6, rate_func=linear)
        panel = side_panel(T("start: pH 2.88", 28, C1), T("weak acid, so", 28, C1), T("not pH 1", 28, C1),
                           center_x=5.3, width=2.6, top=-0.2, buff=0.15)
        self.play(FadeIn(panel), Indicate(Dot(ax.c2p(0, 2.88)), color=C1))
        self.caption("Read pKa straight off the curve at half the volume.", wait=1.5)
        self.ending("Where is the half-equivalence point on your curve?")
