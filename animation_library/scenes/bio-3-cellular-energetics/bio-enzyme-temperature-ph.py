import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-enzyme-temperature-ph",
    "title": "Enzyme rate vs temperature and pH: optimum and denaturation",
    "courses": ["AP Biology"],
    "unit": "Bio 3: Cellular Energetics",
    "ced_topics": ["3.2"],
    "concept": "Raising temperature speeds enzyme reactions (more frequent, energetic collisions) up to an optimum; beyond it hydrogen bonds and other interactions holding the protein's shape break, the active site changes (denaturation) and the rate falls sharply; each enzyme also has an optimum pH",
    "description": "A dot climbs a rate vs temperature curve while a cartoon enzyme's substrate bumps in faster; it peaks at 37 °C; past 40 °C the enzyme's outline warps, the substrate no longer fits and the dot drops toward zero by 50 °C. The graph then switches to rate vs pH with two curves: pepsin (stomach) peaking near pH 2 and trypsin (small intestine) near pH 8.",
    "tags": ["enzyme denaturation", "optimal temperature", "optimal pH", "rate vs temperature graph", "active site shape", "protein structure", "hydrogen bonds break", "pepsin and trypsin", "environmental effects on enzymes", "collision frequency"],
    "aliases": ["why does enzyme activity drop at high temperature", "what does denatured mean", "why do enzymes have an optimum pH"],
    "example": "human enzyme: optimum 37 °C, denatured by ~50 °C; pepsin optimum pH 2, trypsin pH 8",
}


def rate(t):
    s = 14.0 if t <= 37 else 6.0
    return 8 * np.exp(-((t - 37) / s) ** 2)


def drop_y_numbers(ax, ex):
    """Rate has no units here: keep only the x numbers."""
    x0 = ax.c2p(0, 0)[0]
    ex.remove(*[m for m in ex if m.text.isdigit() and m.get_center()[0] < x0])


def enz_pts(k):
    """k = 0 normal shape, k = 1 fully denatured (points interpolated)."""
    a = [(-1, -0.6), (1, -0.6), (1, 0.6), (0.35, 0.6), (0.0, 0.1), (-0.35, 0.6), (-1, 0.6)]
    b = [(-0.8, -0.85), (1.1, -0.4), (0.8, 0.85), (0.45, 0.55), (0.2, 0.45), (-0.25, 0.75), (-1.15, 0.35)]
    return [np.array([(1 - k) * p[0] + k * q[0], (1 - k) * p[1] + k * q[1], 0]) * 1.4 for p, q in zip(a, b)]


class BioEnzymeTemperaturePh(BoardScene):
    def construct(self):
        self.title("Enzymes: temperature and pH")
        ax, ex = board_axes((0, 60, 10), (0, 10, 2), x_len=6.2, y_len=3.9, x_label="°C", y_label="rate", size=20)
        drop_y_numbers(ax, ex)
        VGroup(ax, ex).move_to([-2.8, 0.25, 0])
        curve = ax.plot(rate, x_range=[0, 60], color=C2, stroke_width=4)
        self.play(Create(ax), FadeIn(ex), run_time=0.8)

        ec = np.array([3.9, -0.3, 0])
        tk = ValueTracker(10)
        enz = always_redraw(lambda: Polygon(*[p + ec for p in enz_pts(np.clip((tk.get_value() - 40) / 10, 0, 1))],
                                            color=C1, stroke_width=4).set_fill(C1, 0.35))
        temp = always_redraw(lambda: T(f"{int(round(tk.get_value()))} °C", MID, HI).move_to(ec + UP * 2.4))
        dot = always_redraw(lambda: Dot(ax.c2p(tk.get_value(), rate(tk.get_value())), radius=0.1, color=HI))
        sub = Polygon(*[np.array([x, y, 0]) * 1.4 for x, y in [(-0.33, 0.6), (0.33, 0.6), (0.0, 0.13)]],
                      color=C2, stroke_width=3).set_fill(C2, 0.7)
        sub.move_to(ec + UP * 1.55)
        self.play(FadeIn(enz), Write(temp), FadeIn(dot), FadeIn(sub))
        trail = ax.plot(rate, x_range=[0, 10], color=C2, stroke_width=4)
        self.add(trail)

        def bump(n, rt):
            for _ in range(n):
                self.play(sub.animate.move_to(ec + UP * 0.95), run_time=rt)
                self.play(sub.animate.move_to(ec + UP * 1.55), run_time=rt)

        self.play(tk.animate.set_value(37), Create(ax.plot(rate, x_range=[10, 37], color=C2, stroke_width=4)),
                  run_time=1.8, rate_func=linear)
        bump(2, 0.2)
        self.caption("Warmer: more collisions, so the rate rises.", wait=0.6)
        opt = DashedLine(ax.c2p(37, 0), ax.c2p(37, 8), color=GREY_A, stroke_width=2)
        ol = T("optimum 37 °C", 24, GREY_A).next_to(ax.c2p(37, 8), UP, buff=0.1)
        self.play(Create(opt), Write(ol))
        self.caption("Peak at the optimum: about 37 °C in humans.", wait=1.0)
        self.play(tk.animate.set_value(52), Create(ax.plot(rate, x_range=[37, 52], color=C2, stroke_width=4)),
                  run_time=2.2, rate_func=linear)
        self.play(sub.animate.move_to(ec + UP * 1.2), run_time=0.3)
        self.play(sub.animate.move_to(ec + UP * 1.75), run_time=0.3)
        self.caption("Too hot: bonds break, the active site loses shape.", wait=1.0)
        dl = T("denatured", MID, C3).move_to(ec + DOWN * 1.75)
        self.play(Write(dl))
        self.caption("Denatured: substrate can't bind, rate crashes.", wait=1.0)

        self.play(FadeOut(VGroup(enz, temp, sub, dl, ol, opt, dot)), FadeOut(ax), FadeOut(ex),
                  *[FadeOut(m) for m in self.mobjects if isinstance(m, ParametricFunction)], run_time=0.6)
        ax2, ex2 = board_axes((0, 14, 2), (0, 10, 2), x_len=8.0, y_len=3.9, x_label="pH", y_label="rate", size=20)
        drop_y_numbers(ax2, ex2)
        VGroup(ax2, ex2).move_to([-0.6, 0.2, 0])
        pep = ax2.plot(lambda x: 8 * np.exp(-((x - 2) / 1.1) ** 2), x_range=[0, 14], color=C3, stroke_width=4)
        tryp = ax2.plot(lambda x: 8 * np.exp(-((x - 8) / 1.3) ** 2), x_range=[0, 14], color=C1, stroke_width=4)
        pl = T("pepsin (stomach)", SMALL, C3).next_to(ax2.c2p(2, 8), UR, buff=0.1)
        tl = T("trypsin (intestine)", SMALL, C1).next_to(ax2.c2p(8, 8), UR, buff=0.1)
        self.play(Create(ax2), FadeIn(ex2), run_time=0.8)
        self.play(Create(pep), Write(pl), run_time=1.0)
        self.play(Create(tryp), Write(tl), run_time=1.0)
        self.caption("pH matters too: each enzyme has its own optimum.", wait=1.5)
        self.ending("Is your enzyme above or below its optimum?")
