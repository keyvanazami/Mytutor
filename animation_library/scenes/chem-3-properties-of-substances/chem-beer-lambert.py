import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-beer-lambert",
    "title": "Beer-Lambert law: absorbance and concentration",
    "courses": ["AP Chemistry"],
    "unit": "Chem 3: Properties of Substances and Mixtures",
    "ced_topics": ["3.13"],
    "concept": "Absorbance is directly proportional to concentration (A = εbc), so a calibration line of standards lets you read an unknown's concentration from its absorbance",
    "description": "Light passes through a 1 cm cuvette; as the solution gets more concentrated (0.10 to 0.40 M) it darkens, less light gets through and the absorbance rises 0.15, 0.30, 0.45, 0.60, plotting a straight calibration line through the origin with slope εb = 1.5 M⁻¹; an unknown with A = 0.36 is read across and down to c = 0.24 M.",
    "tags": ["beer-lambert law", "beer's law", "absorbance", "concentration", "calibration curve", "spectrophotometry", "molar absorptivity", "path length", "A = ebc", "unknown concentration"],
    "aliases": ["how to find concentration from absorbance", "what is beer's law", "how to use a calibration curve"],
    "example": "εb = 1.5 M⁻¹; standards 0.10–0.40 M give A = 0.15–0.60; unknown A = 0.36 → 0.24 M",
}


class ChemBeerLambert(BoardScene):
    def construct(self):
        self.title("Beer-Lambert law")
        cy = 1.3
        cuv = Rectangle(width=1.2, height=1.8, color=GREY_A, stroke_width=3).move_to([-4.2, cy, 0])
        c = ValueTracker(0.10)
        fill = always_redraw(lambda: Rectangle(width=1.14, height=1.5, stroke_width=0, fill_color=PURPLE_B,
                                               fill_opacity=min(0.95, 2.0 * c.get_value())).move_to([-4.2, cy - 0.12, 0]))
        beam_in = Arrow([-6.6, cy - 0.12, 0], [-4.85, cy - 0.12, 0], buff=0, color=HI, stroke_width=12,
                        max_tip_length_to_length_ratio=0.25)
        beam_out = always_redraw(lambda: Arrow([-3.55, cy - 0.12, 0], [-1.8, cy - 0.12, 0], buff=0, color=HI,
                                               stroke_width=max(1.5, 12 * 10 ** (-1.5 * c.get_value())),
                                               max_tip_length_to_length_ratio=0.25,
                                               stroke_opacity=max(0.25, 10 ** (-1.5 * c.get_value()))))
        brace = BraceBetweenPoints([-4.8, cy - 1.0, 0], [-3.6, cy - 1.0, 0], DOWN, color=GREY_A)
        bl = T("b = 1 cm", 24, GREY_A).next_to(brace, DOWN, buff=0.06)
        rd = always_redraw(lambda: VGroup(T(f"c = {c.get_value():.2f} M", MID, CHALK),
                                          T(f"A = {1.5 * c.get_value():.2f}", MID, HI)).arrange(DOWN, buff=0.15)
                           .move_to([-4.2, -1.45, 0]))
        self.play(Create(cuv), FadeIn(fill), GrowArrow(beam_in), FadeIn(beam_out), FadeIn(brace), FadeIn(bl), run_time=1)
        self.play(FadeIn(rd))
        self.caption("Light in, less light out: the sample absorbs.", wait=0.6)

        ax, ex = board_axes((0, 0.5, 0.1), (0, 0.8, 0.2), x_len=4.6, y_len=4.0, x_label="c (M)", y_label="A", size=20)
        VGroup(ax, ex).shift(np.array([0.8, -1.85, 0]) - ax.c2p(0, 0))
        self.play(Create(ax), FadeIn(ex), run_time=0.8)
        pts = VGroup()
        for cv in (0.10, 0.20, 0.30, 0.40):
            if cv > 0.1:
                self.play(c.animate.set_value(cv), run_time=0.7)
            d = Dot(ax.c2p(cv, 1.5 * cv), radius=0.1, color=C2)
            pts.add(d)
            self.play(FadeIn(d, scale=0.4), run_time=0.35)
        self.caption("More concentrated: darker, higher absorbance.", wait=0.6)
        ln = Line(ax.c2p(0, 0), ax.c2p(0.5, 0.75), color=C2, stroke_width=4)
        law = T("A = εbc", BIG, HI).move_to([3.0, 2.45, 0])
        self.play(Create(ln), Write(law), run_time=1)
        self.caption("A straight line through 0: A = εbc.", wait=1.0)
        self.play(c.animate.set_value(0.24), run_time=0.8)
        h = DashedLine(ax.c2p(0, 0.36), ax.c2p(0.24, 0.36), color=C3, stroke_width=3)
        v = DashedLine(ax.c2p(0.24, 0.36), ax.c2p(0.24, 0), color=C3, stroke_width=3)
        ul = T("unknown", 24, C3).next_to(ax.c2p(0.24, 0.36), UL, buff=0.1)
        self.play(Create(h), FadeIn(ul), run_time=0.7)
        self.play(Create(v), run_time=0.7)
        self.caption("Unknown: A = 0.36, so c = 0.36 ÷ 1.5 = 0.24 M.", wait=1.6)
        self.ending("Which two of A, ε, b and c does your problem give?")
