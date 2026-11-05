import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-photochemical-smog",
    "title": "Photochemical smog: NO, NO₂ and ozone through the day",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 7: Atmospheric Pollution",
    "ced_topics": ["7.2", "7.1"],
    "concept": "Morning traffic emits NO, which oxidizes to NO₂; sunlight splits NO₂ into NO and a free O atom that joins O₂ to form tropospheric ozone, and VOCs tie up NO so ozone builds up and peaks in the afternoon",
    "description": "A day from 6 am to 6 pm: as rush hour starts, the NO curve peaks first, then NO₂ peaks a couple of hours later, and once the sun climbs the O₃ curve rises and peaks in mid-afternoon. The reactions appear beside the graph in order: NO + O₂ → NO₂, NO₂ + sunlight → NO + O, O + O₂ → O₃, with VOCs keeping NO from destroying the ozone.",
    "tags": ["photochemical smog", "tropospheric ozone", "nitrogen oxides", "NO2", "VOCs", "secondary pollutant", "sunlight", "rush hour traffic", "ground-level ozone", "smog formation"],
    "aliases": ["how does photochemical smog form", "why does ozone peak in the afternoon", "is ozone a primary or secondary pollutant"],
    "example": "NO peaks ~8 am, NO₂ ~10 am, O₃ ~2 pm",
}


class EnvsciPhotochemicalSmog(BoardScene):
    def construct(self):
        self.title("Photochemical smog")
        ax = Axes(x_range=[6, 18, 2], y_range=[0, 10, 2], x_length=6.4, y_length=3.8,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.18,
                               "include_numbers": False}).move_to([-3.2, -0.3, 0])
        hrs = VGroup(*[T(s, 20, GREY_A).next_to(ax.c2p(h, 0), DOWN, buff=0.12) for h, s in ((8, "8am"), (12, "noon"), (16, "4pm"))])
        yl = T("concentration", 22, GREY_A).rotate(PI / 2).next_to(ax.c2p(6, 5), LEFT, buff=0.15)
        self.play(Create(ax), FadeIn(hrs), FadeIn(yl), run_time=0.8)
        g = lambda x, mu, s, a: a * np.exp(-((x - mu) / s) ** 2)
        no = lambda x: 0.4 + g(x, 8, 1.3, 7.5)
        no2 = lambda x: 0.4 + g(x, 10, 1.6, 6.5)
        o3 = lambda x: 0.3 + g(x, 14, 2.1, 8.5)
        t = ValueTracker(6.01)
        cno = always_redraw(lambda: ax.plot(no, x_range=[6, t.get_value()], color=C1, stroke_width=5))
        cno2 = always_redraw(lambda: ax.plot(no2, x_range=[6, t.get_value()], color=C3, stroke_width=5))
        co3 = always_redraw(lambda: ax.plot(o3, x_range=[6, t.get_value()], color=C4, stroke_width=5))
        sun = always_redraw(lambda: Circle(radius=0.22, color=HI, fill_opacity=1).move_to(
            ax.c2p(t.get_value(), 0) + UP * (4.4 + 0.0 * t.get_value()) + UP * 0.0).set_y(
            1.95 + 0.5 * np.sin(np.pi * (t.get_value() - 6) / 12)))
        self.add(cno, cno2, co3, sun)
        leg = VGroup(T("NO", SMALL, C1), T("NO₂", SMALL, C3), T("O₃", SMALL, C4)).arrange(RIGHT, buff=0.4).move_to([3.4, -2.0, 0])
        self.play(FadeIn(leg), run_time=0.3)

        r1 = T("NO + O₂ → NO₂", SMALL, C3)
        r2 = T("NO₂ + sunlight → NO + O", SMALL, HI)
        r3 = T("O + O₂ → O₃", SMALL, C4)
        r4 = T("VOCs tie up NO, so O₃ builds", 24, CHALK)
        src = T("cars emit NO", SMALL, C1)
        panel = side_panel(src, r1, r2, r3, r4, center_x=3.9, width=5.4, top=2.3, buff=0.38)
        self.play(t.animate.set_value(9), FadeIn(panel[0]), run_time=2, rate_func=linear)
        self.caption("Rush hour: cars emit NO.", color=C1, wait=0.3)
        self.play(t.animate.set_value(11), FadeIn(panel[1]), run_time=1.6, rate_func=linear)
        self.caption("NO reacts with O₂ to make brown NO₂.", color=C3, wait=0.3)
        self.play(t.animate.set_value(13), FadeIn(panel[2]), run_time=1.6, rate_func=linear)
        self.caption("Sunlight splits NO₂; the free O forms ozone.", color=HI, wait=0.2)
        self.play(t.animate.set_value(18), FadeIn(panel[3]), run_time=2.4, rate_func=linear)
        self.play(FadeIn(panel[4]), run_time=0.5)
        self.caption("Ozone peaks in the sunny afternoon.", color=C4, wait=1.4)
        self.ending("Is your pollutant emitted directly, or made in the air?")
