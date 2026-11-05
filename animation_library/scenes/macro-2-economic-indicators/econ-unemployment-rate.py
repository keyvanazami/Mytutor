import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-unemployment-rate",
    "title": "The labor force, the unemployment rate and types of unemployment",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 2: Economic Indicators and the Business Cycle",
    "ced_topics": ["2.3"],
    "concept": "The labor force is the employed plus the unemployed (people without a job who are actively looking); the unemployment rate is unemployed ÷ labor force; frictional plus structural unemployment make up the natural rate, cyclical unemployment comes from recessions, and discouraged workers leave the labor force and are not counted",
    "description": "100 adults are drawn as dots: 60 employed, 5 unemployed and 35 not in the labor force (students, retirees); the labor force of 65 is boxed and the rate 5 ÷ 65 ≈ 7.7% computed; the 5 unemployed dots are colored as 2 frictional, 2 structural and 1 cyclical, so the natural rate is 4 ÷ 65 ≈ 6.2%; then one discouraged worker stops looking and moves out of the labor force, and the rate drops to 4 ÷ 64 ≈ 6.3% although nobody found a job.",
    "tags": ["unemployment rate", "labor force", "labor force participation", "frictional unemployment", "structural unemployment", "cyclical unemployment", "natural rate of unemployment", "discouraged workers", "not in the labor force", "full employment"],
    "aliases": ["how to calculate the unemployment rate", "what are the types of unemployment", "why don't discouraged workers count"],
    "example": "60 employed, 5 unemployed, 35 not in labor force: 7.7%; natural rate 6.2%",
}


class EconUnemploymentRate(BoardScene):
    def construct(self):
        self.title("Measuring unemployment")
        dots = VGroup(*[Dot(radius=0.11) for _ in range(100)]).arrange_in_grid(10, 10, buff=0.2)
        dots.move_to([-3.2, -0.1, 0])
        for i, d in enumerate(dots):
            d.set_color(C1 if i < 60 else (C3 if i < 65 else GREY_C))
        self.play(LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.01), run_time=1.5)
        key = side_panel(T("● employed  60", SMALL, C1), T("● unemployed, looking  5", SMALL, C3),
                         T("● not in labor force  35", SMALL, GREY_A), center_x=3.9, width=5.2)
        self.play(Write(key))
        self.caption("100 adults: working, looking, or not looking.", wait=1.0)
        lf = SurroundingRectangle(VGroup(*dots[:65]), color=HI, buff=0.08)
        rate = T("rate = 5 ÷ 65 ≈ 7.7%", MID, HI)
        p = side_panel(*[k.copy() for k in key], T("labor force = 60 + 5 = 65", SMALL, HI), rate, center_x=3.9, width=5.2)
        self.play(Create(lf), ReplacementTransform(key, VGroup(*p[:3])), Write(p[3]))
        self.play(Write(p[4]))
        self.caption("Unemployment rate: unemployed ÷ labor force.", color=HI, wait=1.2)

        types = [(60, C2, "frictional"), (61, C2, "frictional"), (62, C4, "structural"), (63, C4, "structural"), (64, C3, "cyclical")]
        for i, c, _ in types:
            dots[i].generate_target()
            dots[i].target.set_color(c).scale(1.3)
        tp = side_panel(T("● frictional (between jobs)  2", SMALL, C2), T("● structural (skills mismatch)  2", SMALL, C4),
                        T("● cyclical (recession)  1", SMALL, C3), T("natural rate = 4 ÷ 65 ≈ 6.2%", SMALL, HI),
                        center_x=3.9, width=5.2)
        self.play(FadeOut(p), *[MoveToTarget(dots[i]) for i, _, _ in types], Write(tp[:3]))
        self.play(Write(tp[3]))
        self.caption("Frictional + structural = the natural rate.", color=HI, wait=1.4)
        self.play(FadeOut(tp))
        d = dots[63]
        self.play(d.animate.set_color(GREY_C).scale(1 / 1.3).shift(DOWN * 0.0), run_time=0.4)
        lf2 = SurroundingRectangle(VGroup(*dots[:63], dots[64]), color=HI, buff=0.08)
        r2 = side_panel(T("1 worker gives up looking:", SMALL, GREY_A), T("discouraged, not counted", SMALL, GREY_A),
                        T("rate = 4 ÷ 64 ≈ 6.3%", MID, HI), center_x=3.9, width=5.2)
        self.play(Wiggle(d), Write(r2[:2]))
        self.play(Transform(lf, lf2), Write(r2[2]))
        self.caption("The rate falls, but nobody found a job.", color=C3, wait=1.6)
        self.ending("Who is in the labor force in your problem?")
