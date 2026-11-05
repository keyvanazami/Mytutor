import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-photoelectric-effect",
    "title": "The photoelectric effect: photon energy versus work function",
    "courses": ["AP Physics 2"],
    "unit": "Phys 15: Modern Physics",
    "ced_topics": ["15.5", "15.1"],
    "concept": "Light arrives as photons of energy E = hf; an electron is ejected from a metal only if one photon's energy exceeds the work function φ, and then its maximum kinetic energy is K max = hf − φ, no matter how bright the light is",
    "description": "Bright red light (1.9 eV photons, 650 nm) floods a sodium surface with work function 2.3 eV: an energy bar shows each photon falls short of the φ line and no electrons come out. Dimmer ultraviolet light (4.1 eV photons, 300 nm) then hits the plate and electrons fly off; the bar splits into φ = 2.3 eV used to free the electron and K max = 4.1 − 2.3 = 1.8 eV left over.",
    "tags": ["photoelectric effect", "photon energy E = hf", "work function", "threshold frequency", "maximum kinetic energy", "K max = hf − φ", "intensity vs frequency", "particle nature of light", "electron volts", "wave-particle duality"],
    "aliases": ["why doesn't brighter red light eject electrons", "how do I find the maximum kinetic energy of photoelectrons", "what is the work function"],
    "example": "sodium φ = 2.3 eV; red 650 nm (1.9 eV) ejects none; UV 300 nm (4.1 eV) gives K max = 1.8 eV",
}

PHI = 2.3


def photon(start, col, length=0.9):
    return ParametricFunction(lambda t: np.array([t, 0.13 * np.sin(t * 22), 0]), t_range=[0, length], color=col,
                              stroke_width=4).move_to(start)


class P2PhotoelectricEffect(BoardScene):
    def construct(self):
        self.title("The photoelectric effect")
        plate = Rectangle(width=0.5, height=4.6, stroke_color=GREY_A, stroke_width=3).set_fill(GREY_D, 0.9).move_to([-0.6, 0.1, 0])
        pl = T("sodium", 22, GREY_A).next_to(plate, DOWN, buff=0.08)
        self.play(FadeIn(plate), FadeIn(pl), run_time=0.6)
        # energy bar
        ax0, s = np.array([3.4, -2.3, 0]), 0.95
        base = Line(ax0 + LEFT * 1.2, ax0 + RIGHT * 1.4, color=GREY_B, stroke_width=2)
        phil = DashedLine(ax0 + LEFT * 1.2 + UP * PHI * s, ax0 + RIGHT * 1.4 + UP * PHI * s, color=C3, stroke_width=3)
        phit = T("φ = 2.3 eV", 22, C3).next_to(phil, RIGHT, buff=0.1)
        ttl = T("energy of one photon", 22, GREY_A).move_to(ax0 + UP * 4.65 + RIGHT * 0.2)
        self.play(Create(base), Create(phil), FadeIn(phit), FadeIn(ttl), run_time=0.8)
        self.caption("Sodium: it takes 2.3 eV to free an electron.", wait=1.0)
        surf = -0.85
        reds = VGroup(*[photon([-6.0, y, 0], RED) for y in np.linspace(-1.9, 2.1, 9)])
        bar_r = Rectangle(width=1.0, height=1.9 * s, stroke_width=0).set_fill(RED, 0.8).move_to(ax0, aligned_edge=DOWN)
        lr = T("1.9 eV", 22, RED).next_to(bar_r, LEFT, buff=0.1)
        self.play(FadeIn(reds), GrowFromEdge(bar_r, DOWN), FadeIn(lr), run_time=0.6)
        self.play(reds.animate.shift(RIGHT * (surf - (-6.0) - 0.45)), run_time=1.3, rate_func=linear)
        self.play(FadeOut(reds), run_time=0.3)
        self.caption("Bright red light: many photons of only 1.9 eV.", color=RED, wait=0.3)
        reds2 = VGroup(*[photon([-6.0, y, 0], RED) for y in np.linspace(-1.7, 1.9, 9)])
        self.add(reds2)
        self.play(reds2.animate.shift(RIGHT * (surf - (-6.0) - 0.45)), run_time=1.3, rate_func=linear)
        self.play(FadeOut(reds2), run_time=0.3)
        self.caption("1.9 eV < 2.3 eV: no electrons, however bright.", wait=1.0)
        self.play(FadeOut(bar_r), FadeOut(lr), run_time=0.4)
        uvs = VGroup(*[photon([-6.0, y, 0], PURPLE_A) for y in (-1.2, 0.1, 1.4)])
        bar_u1 = Rectangle(width=1.0, height=PHI * s, stroke_width=0).set_fill(C3, 0.7).move_to(ax0, aligned_edge=DOWN)
        bar_u2 = Rectangle(width=1.0, height=(4.1 - PHI) * s, stroke_width=0).set_fill(C2, 0.8).next_to(bar_u1, UP, buff=0)
        lu = T("4.1 eV", 22, PURPLE_A).next_to(bar_u2, LEFT, buff=0.1).align_to(bar_u2, UP)
        self.play(FadeIn(uvs), GrowFromEdge(bar_u1, DOWN), run_time=0.6)
        self.play(GrowFromEdge(bar_u2, DOWN), FadeIn(lu), uvs.animate.shift(RIGHT * (surf - (-6.0) - 0.45)), run_time=1.3, rate_func=linear)
        es = VGroup(*[VGroup(Dot(radius=0.1, color=C2), T("e⁻", 20, C2).shift(UP * 0.25)).move_to([surf - 0.2, y, 0]) for y in (-1.2, 0.1, 1.4)])
        self.remove(uvs)
        self.add(es)
        self.caption("UV light: 4.1 eV photons knock electrons out.", color=PURPLE_A, wait=0.2)
        self.play(*[e.animate.shift(np.array([-3.4, 0.5 * (i - 1), 0])) for i, e in enumerate(es)], run_time=1.5)
        kl = T("K max = 1.8 eV", 22, C2).next_to(bar_u2, RIGHT, buff=0.1)
        self.play(FadeIn(kl))
        self.caption("K max = hf − φ = 4.1 − 2.3 = 1.8 eV.", color=C2, wait=1.5)
        self.ending("Is each photon's energy bigger than the work function?")
