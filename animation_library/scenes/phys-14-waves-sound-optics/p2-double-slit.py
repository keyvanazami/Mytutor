import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-double-slit",
    "title": "Double-slit interference: path difference and bright fringes",
    "courses": ["AP Physics 2"],
    "unit": "Phys 14: Waves, Sound, and Physical Optics",
    "ced_topics": ["14.8"],
    "concept": "Light through two narrow slits spreads as two coherent circular waves; where the path difference is a whole number of wavelengths (d sin θ = mλ) they interfere constructively and make bright fringes, and halfway between they cancel",
    "description": "Plane waves reach a barrier with two slits and circular crests spread from each slit and overlap. An intensity curve grows beside the screen, bright at the center and at the first-order fringes. Two paths to the first bright fringe are drawn and their difference is labeled one wavelength. A panel applies the small-angle result y = mλL/d to 600 nm light, d = 0.10 mm and L = 2.0 m: fringes 1.2 cm apart.",
    "tags": ["double-slit interference", "Young's experiment", "path difference", "constructive interference", "destructive interference", "d sin θ = mλ", "bright fringes", "fringe spacing", "wave nature of light", "coherent sources"],
    "aliases": ["why are there bright and dark fringes in the double slit", "how do I find fringe spacing", "what is path difference"],
    "example": "λ = 600 nm, d = 0.10 mm, L = 2.0 m: fringe spacing 1.2 cm",
}

BX, SX, D2, LAM, YM = -4.8, 1.2, 0.7, 0.3, 2.55
S1, S2 = np.array([BX, D2, 0]), np.array([BX, -D2, 0])


def arc_in(c, r, col, op):
    lo = np.arcsin(np.clip((-YM - c[1]) / r, -1, 1))
    hi = np.arcsin(np.clip((YM - c[1]) / r, -1, 1))
    lo, hi = max(lo, -PI / 2), min(hi, PI / 2)
    # keep left of the screen: x = cx + r cos θ <= SX
    if r > SX - c[0]:
        a = np.arccos((SX - c[0]) / r)
        lo2, hi2 = max(lo, a), hi
        lo3, hi3 = lo, min(hi, -a)
        g = VGroup()
        for l, h in ((lo2, hi2), (lo3, hi3)):
            if h - l > 0.02:
                g.add(Arc(radius=r, start_angle=l, angle=h - l, arc_center=c, color=col, stroke_width=2, stroke_opacity=op))
        return g
    return Arc(radius=r, start_angle=lo, angle=hi - lo, arc_center=c, color=col, stroke_width=2, stroke_opacity=op)


def intensity(y):
    p = np.array([SX, y, 0])
    dd = np.linalg.norm(p - S1) - np.linalg.norm(p - S2)
    return np.cos(PI * dd / LAM) ** 2


class P2DoubleSlit(BoardScene):
    def construct(self):
        self.title("Double-slit interference")
        bar = VGroup(Line([BX, YM, 0], [BX, D2 + 0.08, 0]), Line([BX, D2 - 0.08, 0], [BX, -D2 + 0.08, 0]),
                     Line([BX, -D2 - 0.08, 0], [BX, -YM, 0])).set_stroke(GREY_A, 6)
        screen = Line([SX, YM, 0], [SX, -YM, 0], color=GREY_A, stroke_width=6)
        self.play(Create(bar), Create(screen), run_time=0.8)
        clock = ValueTracker(0)
        clock.add_updater(lambda m, dt: m.increment_value(dt))
        self.add(clock)
        v = 0.9
        op = ValueTracker(0.8)

        def waves():
            t = clock.get_value()
            g = VGroup()
            ph = (v * t) % LAM
            for x in np.arange(BX - ph - 0.0001, -6.7, -LAM):
                g.add(Line([x, -YM, 0], [x, YM, 0], color=C1, stroke_width=2, stroke_opacity=op.get_value()))
            front = v * t
            for c in (S1, S2):
                r = ph
                while r < min(front, SX - BX + 2.5):
                    if r > 0.05:
                        g.add(arc_in(c, r, C1, op.get_value()))
                    r += LAM
            return g
        wv = always_redraw(waves)
        self.add(wv)
        self.caption("Light waves reach two narrow slits.", wait=1.6)
        self.caption("Each slit sends out circular waves.", wait=2.4)
        ys = np.linspace(-YM, YM, 300)
        curve = VMobject(color=HI, stroke_width=4).set_points_smoothly([[SX + 0.1 + 1.1 * intensity(y), y, 0] for y in ys])
        self.play(Create(curve), run_time=1.5)
        self.caption("Crest meets crest: bright. Crest meets trough: dark.", wait=1.2)
        self.play(op.animate.set_value(0.25), run_time=0.5)
        # first bright fringe above centre
        yy = ys[(ys > 0.4) & (ys < 2.4)]
        y1 = yy[np.argmax([intensity(y) for y in yy])]
        P = np.array([SX, y1, 0])
        paths = VGroup(Line(S1, P, color=C3, stroke_width=4), Line(S2, P, color=C4, stroke_width=4))
        lab = T("r₂ − r₁ = λ", SMALL, HI).next_to(P, LEFT, buff=0.25).shift(UP * 0.35)
        lab.add_to_back(BackgroundRectangle(lab, color=BOARD, fill_opacity=0.9, buff=0.05))
        self.play(Create(paths), FadeIn(lab), run_time=1.2)
        self.caption("Bright where path difference = mλ: d sin θ = mλ.", color=HI, wait=1.2)
        panel = side_panel(T("y = mλL / d", SMALL, HI), T("λ = 600 nm", 22), T("d = 0.10 mm", 22), T("L = 2.0 m", 22),
                           T("y₁ = 1.2 cm", SMALL, C2), center_x=4.9, width=2.6, top=2.4, buff=0.25)
        self.play(Write(panel), run_time=1.2)
        self.caption("For 600 nm light: bright fringes 1.2 cm apart.", wait=1.4)
        self.ending("What path difference gives the fringe in your problem?")
