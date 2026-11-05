import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-nuclear-fission-half-life",
    "title": "Nuclear fission and half-life",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 6: Energy Resources and Consumption",
    "ced_topics": ["6.6"],
    "concept": "In a nuclear reactor a neutron splits a uranium-235 nucleus, releasing heat and more neutrons that split more nuclei (a chain reaction); the radioactive waste decays by half every half-life, so it stays dangerous for a very long time",
    "description": "A neutron hits a U-235 nucleus, which splits into two fragments, a burst of heat and three neutrons that fly off and split three more nuclei. Then a half-life graph: 100 g of a radioactive isotope with a 30-year half-life drops to 50 g, 25 g and 12.5 g at 30, 60 and 90 years, with dashed guides at each half-life.",
    "tags": ["nuclear fission", "chain reaction", "uranium-235", "nuclear power", "half-life", "radioactive decay", "radioactive waste", "control rods", "neutrons", "half-life calculation"],
    "aliases": ["how does a nuclear reactor make heat", "how do I calculate half-life", "why is nuclear waste dangerous so long"],
    "example": "U-235 + neutron → fragments + 3 neutrons + heat; 100 g, half-life 30 years → 12.5 g after 90 years",
}


class EnvsciNuclearFissionHalfLife(BoardScene):
    def construct(self):
        self.title("Fission and half-life")
        u = atom("U-235", C2, radius=0.55, size=22).move_to([-3.6, 0.5, 0])
        n0 = Dot([-6.3, 0.5, 0], radius=0.11, color=CHALK)
        nl = T("neutron", 22, CHALK).next_to(n0, UP, buff=0.12)
        self.play(FadeIn(u), FadeIn(n0), FadeIn(nl), run_time=0.6)
        self.play(n0.animate.move_to(u.get_center() + LEFT * 0.55), FadeOut(nl), run_time=0.8)
        f1 = atom("", C3, radius=0.38).move_to(u.get_center())
        f2 = atom("", C1, radius=0.38).move_to(u.get_center())
        flash = Circle(radius=0.2, color=HI, fill_opacity=0.8).move_to(u.get_center())
        self.remove(n0)
        self.play(ReplacementTransform(u, VGroup(f1, f2)), run_time=0.2)
        self.play(f1.animate.shift(UP * 1.3 + LEFT * 0.6), f2.animate.shift(DOWN * 1.3 + LEFT * 0.6),
                  flash.animate.scale(6).set_opacity(0), run_time=0.8)
        heat = T("heat", MID, HI).move_to([-4.8, 0.5, 0])
        self.play(FadeIn(heat), run_time=0.3)
        self.caption("A neutron splits U-235: fragments + heat.", color=HI, wait=0.3)

        targets = [atom("U", C2, radius=0.35, size=22).move_to(p) for p in ([-0.8, 1.9, 0], [-0.4, 0.5, 0], [-0.8, -0.9, 0])]
        ns = [Dot(u.get_center(), radius=0.1, color=CHALK) for _ in targets]
        self.play(*[FadeIn(t) for t in targets], *[FadeIn(n) for n in ns], run_time=0.3)
        self.play(*[n.animate.move_to(t.get_center() + LEFT * 0.35) for n, t in zip(ns, targets)], run_time=0.8)
        bursts = [Circle(radius=0.15, color=HI, fill_opacity=0.8).move_to(t) for t in targets]
        self.remove(*ns)
        self.play(*[t.animate.scale(1.4).set_opacity(0) for t in targets], *[b.animate.scale(5).set_opacity(0) for b in bursts], run_time=0.7)
        self.caption("3 new neutrons split 3 more: a chain reaction.", wait=0.4)
        self.caption("Its heat makes steam to spin a turbine.", wait=0.3)
        self.play(*[FadeOut(m) for m in (f1, f2, heat)], run_time=0.4)

        ax, ex = board_axes((0, 90, 30), (0, 100, 25), x_len=5.6, y_len=3.8, x_label="years", y_label="", size=20)
        VGroup(ax, ex).move_to([2.6, -0.1, 0])
        yl = T("grams left", 22, GREY_A).next_to(ax.c2p(0, 100), UP, buff=0.15)
        self.play(Create(ax), FadeIn(ex), FadeIn(yl), run_time=0.8)
        curve = ax.plot(lambda t: 100 * 0.5 ** (t / 30), x_range=[0, 90], color=C3, stroke_width=5)
        self.play(Create(curve), run_time=1.6)
        self.caption("Waste decays: half is gone every half-life.", color=C3, wait=0.2)
        panel = VGroup()
        for k, (t, m) in enumerate(((30, 50), (60, 25), (90, 12.5))):
            g = dashed_to_axes(ax, t, m, color=C3)
            lab = T(f"{m:g} g", 22, C3).next_to(ax.c2p(t, m), UR, buff=0.06)
            self.play(Create(g), FadeIn(lab), run_time=0.6)
            panel.add(g, lab)
        steps = T("100 → 50 → 25 → 12.5 g", SMALL, HI).move_to([-3.8, -1.5, 0])
        hl = T("half-life = 30 years", SMALL, CHALK).move_to([-3.8, -0.9, 0])
        self.play(FadeIn(hl), FadeIn(steps), run_time=0.6)
        self.caption("3 half-lives = 90 years leaves 1/8 of it.", color=HI, wait=1.4)
        self.ending("How many half-lives fit in the time in your problem?")
