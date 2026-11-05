import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-doppler-effect",
    "title": "The Doppler effect: a moving source bunches its waves",
    "courses": ["AP Physics 2"],
    "unit": "Phys 14: Waves, Sound, and Physical Optics",
    "ced_topics": ["14.5"],
    "concept": "When a wave source moves, each crest spreads from where the source was when it was emitted, so crests bunch up ahead of the source (shorter wavelength, higher observed frequency) and spread out behind it (longer wavelength, lower frequency)",
    "description": "A 400 Hz sound source moves right at 85 m/s (sound travels at 340 m/s). Each new circular crest is centered where the source was when it left, so the circles crowd together on the right and spread apart on the left. A listener ahead hears 400 × 340/(340 − 85) ≈ 533 Hz and one behind hears 400 × 340/(340 + 85) = 320 Hz.",
    "tags": ["Doppler effect", "moving source", "observed frequency", "wavelength compressed", "higher pitch approaching", "lower pitch receding", "sound waves", "f' = f v/(v − vs)", "siren passing", "redshift blueshift"],
    "aliases": ["why does a siren change pitch as it passes", "how do I find the observed frequency for a moving source", "what is the Doppler effect"],
    "example": "f = 400 Hz, v = 340 m/s, source at 85 m/s: 533 Hz ahead, 320 Hz behind",
}

YM, XL, XR = 2.55, -6.7, 6.7


def clipped_circle(c, r, col, op=1.0):
    """The parts of a circle that lie inside the board box."""
    th = np.linspace(0, TAU, max(24, int(r * 40)))
    pts = c + r * np.stack([np.cos(th), np.sin(th), 0 * th], axis=1)
    inside = (np.abs(pts[:, 1]) <= YM) & (pts[:, 0] >= XL) & (pts[:, 0] <= XR)
    g = VGroup()
    if inside.all():
        return Circle(radius=r, color=col, stroke_width=3, stroke_opacity=op).move_to(c)
    k = int(np.argmin(inside))  # start at an outside point so runs don't wrap
    pts, inside = np.roll(pts, -k, axis=0), np.roll(inside, -k)
    run = []
    for p, ok in zip(pts, inside):
        if ok:
            run.append(p)
        else:
            if len(run) > 1:
                g.add(VMobject(color=col, stroke_width=3, stroke_opacity=op).set_points_as_corners(run))
            run = []
    if len(run) > 1:
        g.add(VMobject(color=col, stroke_width=3, stroke_opacity=op).set_points_as_corners(run))
    return g


class P2DopplerEffect(BoardScene):
    def construct(self):
        self.title("The Doppler effect")
        clock = ValueTracker(0)
        clock.add_updater(lambda m, dt: m.increment_value(dt))
        v, vs, T0, xs0 = 1.2, 0.3, 0.55, -2.6
        y0 = 0.0
        src = lambda t: np.array([xs0 + vs * t, y0, 0])

        def scene_waves():
            t = clock.get_value()
            g = VGroup()
            k = 0
            while k * T0 <= t:
                r = v * (t - k * T0)
                if r < 7.5:
                    g.add(clipped_circle(src(k * T0), r, C1))
                k += 1
            g.add(VGroup(Circle(radius=0.2, color=HI).set_fill(HI, 1), T("S", 20, BOARD)).move_to(src(t)))
            return g
        ears = VGroup(VGroup(Dot([5.4, y0, 0], radius=0.14, color=C2), T("ahead", 22, C2).move_to([5.4, -0.45, 0])),
                      VGroup(Dot([-6.2, y0, 0], radius=0.14, color=C3), T("behind", 22, C3).move_to([-6.2, -0.45, 0])))
        self.add(ears)
        self.add(clock)
        w = always_redraw(scene_waves)
        self.add(w)
        arrow = always_redraw(lambda: Arrow(src(clock.get_value()) + UP * 0.35, src(clock.get_value()) + UP * 0.35 + RIGHT * 0.9,
                                            buff=0, color=HI, stroke_width=5, max_tip_length_to_length_ratio=0.3))
        self.add(arrow)
        self.caption("A 400 Hz source moves right at 85 m/s.", wait=1.4)
        self.caption("Each crest spreads from where the source was.", wait=1.6)
        self.caption("Ahead: crests bunch up, shorter λ, higher f.", color=C2, wait=1.6)
        self.caption("Behind: crests spread out, longer λ, lower f.", color=C3, wait=1.4)
        clock.clear_updaters()
        hz = VGroup(T("533 Hz", MID, C2).move_to([5.4, 0.55, 0]), T("320 Hz", MID, C3).move_to([-5.9, 0.55, 0]))
        for h in hz:
            h.add_to_back(BackgroundRectangle(h, color=BOARD, fill_opacity=0.9, buff=0.06))
        self.play(FadeIn(hz))
        self.caption("Ahead: 400 × 340 / (340 − 85) ≈ 533 Hz.", color=C2, wait=1.4)
        self.caption("Behind: 400 × 340 / (340 + 85) = 320 Hz.", color=C3, wait=1.4)
        self.ending("Is your source moving toward or away from the listener?")
