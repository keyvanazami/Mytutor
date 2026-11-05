import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-biot-savart-loop",
    "title": "Biot–Savart law: the field at the center of a current loop",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 12: Magnetic Fields and Electromagnetism",
    "ced_topics": ["12.3"],
    "concept": "The Biot–Savart law dB = μ₀I dl × r̂ /(4πr²) adds up the field of each current element; at the center of a circular loop every element is the same distance R away and perpendicular to r̂, so all dB point the same way and B = μ₀I/(2R)",
    "description": "A circular loop carries current counterclockwise. One element dl at a time lights up with a line to the center; each adds a dB out of the page, shown as a ⊙ at the center that grows while a bar fills. After going all the way round, the sum is B = μ₀I(2πR)/(4πR²) = μ₀I/2R, which for 5 A and R = 10 cm is about 31 μT.",
    "tags": ["Biot-Savart law", "magnetic field of a current loop", "field at center of loop", "B = mu0 I / 2R", "current element dl", "dl cross r", "right-hand rule loop", "superposition of dB", "out of the page"],
    "aliases": ["how do I use the Biot-Savart law", "what is the magnetic field at the center of a loop", "why do all the dB point the same way"],
    "example": "I = 5 A, R = 0.10 m: B = μ₀I/2R ≈ 3.1 × 10⁻⁵ T",
}


class EmBiotSavartLoop(BoardScene):
    def construct(self):
        self.title("Field at the center of a loop")
        C = np.array([-3.2, -0.1, 0])
        R = 2.2
        ring = Circle(radius=R, color=C3, stroke_width=6).move_to(C)
        dirs = VGroup(*[Arrow(C + R * np.array([np.cos(a), np.sin(a), 0]), C + R * np.array([np.cos(a + 0.35), np.sin(a + 0.35), 0]),
                              buff=0, color=C3, stroke_width=6, max_tip_length_to_length_ratio=0.5) for a in (0.3, 0.3 + TAU / 3, 0.3 + 2 * TAU / 3)])
        il = T("I", SMALL, C3).move_to(C + (R + 0.35) * np.array([np.cos(0.5), np.sin(0.5), 0]))
        self.play(Create(ring), FadeIn(dirs), Write(il), run_time=1.2)
        cdot = Dot(C, color=HI, radius=0.06)
        self.play(FadeIn(cdot))
        self.caption("Current runs counterclockwise around the loop.", color=C3, wait=0.6)
        meter_bg = Rectangle(width=0.5, height=3.6, stroke_color=GREY_B, stroke_width=2).move_to([0.6, -0.3, 0])
        mlab = T("B", SMALL, HI).next_to(meter_bg, UP, buff=0.12)
        self.play(Create(meter_bg), Write(mlab))
        n = 8
        level = ValueTracker(0.0)
        fill = always_redraw(lambda: Rectangle(width=0.5, height=max(3.6 * level.get_value(), 0.001), stroke_width=0,
                                               fill_color=HI, fill_opacity=0.8).move_to(meter_bg.get_bottom(), aligned_edge=DOWN))
        sym = always_redraw(lambda: VGroup(Circle(radius=0.15 + 0.4 * level.get_value(), color=HI, stroke_width=4),
                                           Dot(radius=0.05 + 0.08 * level.get_value(), color=HI)).move_to(C))
        self.add(fill, sym)
        for k in range(n):
            a = PI / 2 + k * TAU / n
            p = C + R * np.array([np.cos(a), np.sin(a), 0])
            t = np.array([-np.sin(a), np.cos(a), 0])
            el = Arrow(p - t * 0.35, p + t * 0.35, buff=0, color=HI, stroke_width=8, max_tip_length_to_length_ratio=0.4)
            rl = DashedLine(p, C, color=GREY_A, stroke_width=2)
            grp = VGroup(el, rl)
            if k == 0:
                dl = T("dl", SMALL, HI).next_to(el, UP, buff=0.1)
                rr = T("R", SMALL, GREY_A).next_to(rl, RIGHT, buff=0.1)
                grp.add(dl, rr)
                self.play(FadeIn(grp), run_time=0.6)
                self.play(level.animate.set_value((k + 1) / n), run_time=0.6)
                self.caption("Each dl adds dB out of the page (dl ⊥ r).", color=HI, wait=0.8)
                self.play(FadeOut(grp), run_time=0.3)
            else:
                self.play(FadeIn(grp), level.animate.set_value((k + 1) / n), run_time=0.45)
                self.play(FadeOut(grp), run_time=0.2)
        self.caption("Every piece is distance R away: all dB add.", wait=0.6)
        panel = side_panel(T("dB = μ₀ I dl / (4πR²)", SMALL), T("Σ dl = 2πR", SMALL),
                           T("B = μ₀ I / (2R)", MID, HI), T("5 A, R = 0.10 m:", SMALL, C2), T("B ≈ 3.1 × 10⁻⁵ T", SMALL, C2),
                           center_x=4.4, width=4.2, top=2.4)
        self.play(Write(panel), run_time=1.8)
        self.caption("Add dB around the loop: B = μ₀I / 2R.", color=HI, wait=1.6)
        self.ending("Which way does dl × r̂ point in your setup?")
