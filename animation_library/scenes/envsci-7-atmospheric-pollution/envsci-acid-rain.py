import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-acid-rain",
    "title": "Acid rain: from smokestack to lake",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 7: Atmospheric Pollution",
    "ced_topics": ["7.7"],
    "concept": "SO₂ and NOx from burning fossil fuels react with water in the air to form sulfuric and nitric acid, which fall downwind as acid deposition, lowering the pH of lakes and soils; each pH unit is ten times more acidic, and limestone (CaCO₃) can buffer the acid",
    "description": "A coal plant puffs SO₂ and NOx that drift downwind into a cloud, where the labels change to H₂SO₄ and HNO₃; rain falls on a lake and a pH pointer slides from 5.6 (normal rain) to 4.2, while the scale shows each step down is ten times more acidic. A note shows limestone neutralizing the acid.",
    "tags": ["acid rain", "acid deposition", "sulfur dioxide", "nitrogen oxides", "sulfuric acid", "nitric acid", "pH scale", "limestone buffer", "coal power plants", "lake acidification"],
    "aliases": ["what causes acid rain", "how much more acidic is pH 4 than pH 5", "how does limestone help with acid rain"],
    "example": "normal rain pH 5.6, acid rain pH 4.2; pH 4 is 10 times more acidic than pH 5",
}


class EnvsciAcidRain(BoardScene):
    def construct(self):
        self.title("Acid rain")
        ground = Line([-6.6, -1.6, 0], [6.6, -1.6, 0], color=GREY_B, stroke_width=3)
        plant = VGroup(Rectangle(width=1.2, height=0.8, stroke_color=GREY_A, fill_color=GREY_D, fill_opacity=1).move_to([-5.4, -1.2, 0]),
                       Rectangle(width=0.3, height=1.4, stroke_color=GREY_A, fill_color=GREY_B, fill_opacity=1).move_to([-5.0, -0.5, 0]))
        pl = T("coal plant", 22, GREY_A).next_to(plant, DOWN, buff=0.12)
        lake = Ellipse(width=3.2, height=0.6, color=C1, fill_opacity=0.6).move_to([3.4, -1.6, 0])
        ll = T("lake", 22, C1).next_to(lake, DOWN, buff=0.1)
        self.play(Create(ground), FadeIn(plant), FadeIn(pl), FadeIn(lake), FadeIn(ll), run_time=0.8)
        top = plant[1].get_top()
        gases = VGroup(T("SO₂", SMALL, C3), T("NOx", SMALL, C3)).arrange(RIGHT, buff=0.3).next_to(top, UP, buff=0.15).set_z_index(3)
        self.play(FadeIn(gases, shift=UP * 0.3), run_time=0.6)
        self.caption("Burning coal releases SO₂ and NOx.", wait=0.3)
        wind = Arrow([-3.6, 2.4, 0], [-1.2, 2.4, 0], buff=0, color=GREY_A, stroke_width=4)
        wl = T("wind", 22, GREY_A).next_to(wind, UP, buff=0.08)
        cloud = VGroup(*[Circle(radius=r, color=GREY_A, fill_opacity=0.85).shift(RIGHT * dx + UP * dy)
                         for r, dx, dy in ((0.5, -0.8, 0), (0.65, 0, 0.15), (0.5, 0.8, 0), (0.4, 1.4, -0.1))]).move_to([3.2, 1.7, 0])
        self.play(GrowArrow(wind), FadeIn(wl), FadeIn(cloud), gases.animate.move_to([3.2, 1.7, 0]), run_time=1.6)
        acids = VGroup(T("H₂SO₄", SMALL, BOARD), T("HNO₃", SMALL, BOARD)).arrange(RIGHT, buff=0.3).move_to([3.2, 1.75, 0]).set_z_index(3)
        self.play(ReplacementTransform(gases, acids), run_time=0.8)
        self.caption("In clouds they react with water to form acids.", color=C3, wait=0.3)

        drops = VGroup(*[Line([x, 0.9, 0], [x - 0.1, 0.5, 0], color=C3, stroke_width=4) for x in np.linspace(2.2, 4.4, 7)])
        self.play(LaggedStart(*[d.animate.shift(DOWN * 2.2).set_opacity(0.2) for d in drops], lag_ratio=0.1), run_time=1.4)
        lake2 = lake.copy().set_color(C3).set_fill(C3, 0.6)

        # pH scale
        sc = VGroup()
        x0, step = -3.6, 0.95
        for i, ph in enumerate(range(3, 9)):
            c = interpolate_color(ManimColor(RED_C), ManimColor(BLUE_C), i / 5)
            r = Rectangle(width=step, height=0.35, stroke_width=0, fill_color=c, fill_opacity=0.9).move_to([x0 + i * step, -2.35, 0])
            sc.add(VGroup(r, T(str(ph), 20, CHALK).move_to(r)))
        pos = lambda ph: x0 + (ph - 3) * step
        val = ValueTracker(5.6)
        ptr = always_redraw(lambda: Triangle(color=HI, fill_opacity=1).scale(0.14).rotate(PI).move_to([pos(val.get_value()), -2.0, 0]))
        read = always_redraw(lambda: T(f"pH {val.get_value():.1f}", SMALL, HI).move_to([pos(val.get_value()) + 0.0, -1.0, 0]))
        sl = T("pH", 22, GREY_A).next_to(sc, LEFT, buff=0.15)
        self.play(FadeIn(sc), FadeIn(sl), FadeIn(ptr), FadeIn(read), run_time=0.6)
        self.caption("Normal rain is about pH 5.6.", wait=0.3)
        self.play(val.animate.set_value(4.2), Transform(lake, lake2), run_time=1.6)
        self.caption("Acid rain: pH 4.2. The lake turns acidic.", color=C3, wait=0.3)
        ten = VGroup(*[CurvedArrow([pos(p) + 0.1, -2.6, 0], [pos(p - 1) - 0.1, -2.6, 0], angle=-1.2, color=CHALK, stroke_width=3,
                                   tip_length=0.15) for p in (6, 5)])
        tl = T("×10 each step", 22, CHALK).move_to([-0.2, -1.25, 0])
        self.play(Create(ten), FadeIn(tl), run_time=0.8)
        self.caption("Each pH unit down is 10 times more acidic.", wait=0.6)
        lime = T("limestone (CaCO₃) neutralizes acid", 22, C2).move_to([3.4, -0.65, 0])
        self.play(FadeIn(lime), run_time=0.5)
        self.caption("Limestone soils and rock buffer acid rain.", color=C2, wait=1.2)
        self.ending("Which gas and which acid are in your problem?")
