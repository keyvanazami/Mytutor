import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-capacitor-dielectric",
    "title": "Inserting a dielectric into an isolated capacitor",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 10: Conductors and Capacitors",
    "ced_topics": ["10.3", "10.4"],
    "concept": "A dielectric polarizes and partly cancels the field between the plates, so C = κε₀A/d grows by κ; with the battery removed Q is fixed, so V = Q/C, E and the stored energy Q²/2C all drop by κ",
    "description": "A parallel-plate capacitor holds 12 μC with the battery removed; downward field arrows fill the gap. A κ = 2 slab slides in, its molecules line up with − near the + plate and + near the − plate, and the field arrows shrink to half. A table updates: Q stays 12 μC, C goes 3 → 6 μF, V 4 → 2 V and U 24 → 12 μJ.",
    "tags": ["dielectric", "dielectric constant kappa", "capacitance with dielectric", "parallel plate capacitor", "C = kappa epsilon0 A / d", "polarization", "isolated capacitor charge constant", "energy stored in capacitor", "battery disconnected"],
    "aliases": ["what happens when you put a dielectric in a capacitor", "does voltage go up or down with a dielectric", "why does a dielectric increase capacitance"],
    "example": "Q = 12 μC, C₀ = 3 μF, V₀ = 4 V, κ = 2 → C = 6 μF, V = 2 V, U 24 → 12 μJ",
}


class EmCapacitorDielectric(BoardScene):
    def construct(self):
        self.title("Capacitor with a dielectric")
        cx, w, gap = -3.3, 4.2, 2.6
        top = Rectangle(width=w, height=0.16, stroke_width=0, fill_color=GREY_A, fill_opacity=1).move_to([cx, gap / 2, 0])
        bot = top.copy().move_to([cx, -gap / 2, 0])
        plus = VGroup(*[T("+", SMALL, C3).move_to([cx + x, gap / 2 + 0.3, 0]) for x in np.linspace(-1.8, 1.8, 8)])
        minus = VGroup(*[T("−", SMALL, C1).move_to([cx + x, -gap / 2 - 0.3, 0]) for x in np.linspace(-1.8, 1.8, 8)])
        self.play(FadeIn(top), FadeIn(bot), FadeIn(plus), FadeIn(minus))
        xs = np.linspace(-1.6, 1.6, 5)
        field = VGroup(*[Arrow([cx + x, 1.05, 0], [cx + x, -1.05, 0], buff=0, color=HI, stroke_width=5,
                               max_tip_length_to_length_ratio=0.12) for x in xs])
        self.play(LaggedStart(*[GrowArrow(a) for a in field], lag_ratio=0.1))
        tab, cells = grid_table([["", "before", "after"], ["Q", "12 μC", ""], ["C", "3 μF", ""], ["V", "4 V", ""], ["U", "24 μJ", ""]],
                                size=26, row_height=0.62, col_width=1.5)
        tab.move_to([3.6, 0.0, 0])
        self.play(FadeIn(tab))
        self.caption("Battery removed: Q stays 12 μC on the plates.", wait=1.0)

        slab = Rectangle(width=w - 0.2, height=gap - 0.5, stroke_color=C2, stroke_width=3, fill_color=C2, fill_opacity=0.25)
        slab.move_to([cx - 7, 0, 0])
        klab = T("κ = 2", SMALL, C2)
        klab.add_updater(lambda m: m.next_to(slab, LEFT, buff=0.35))
        self.add(slab, klab)
        self.play(slab.animate.move_to([cx, 0, 0]), run_time=1.6)
        self.caption("Slide in a dielectric slab with κ = 2.", color=C2, wait=0.6)
        pol = VGroup()
        for x in (-1.2, 0.0, 1.2):
            pol.add(T("−", SMALL, C1).move_to([cx + x - 0.35, 0.8, 0]), T("+", SMALL, C3).move_to([cx + x - 0.35, -0.8, 0]))
        self.play(FadeIn(pol))
        short = VGroup(*[Arrow([cx + x, 0.53, 0], [cx + x, -0.53, 0], buff=0, color=HI, stroke_width=5,
                               max_tip_length_to_length_ratio=0.25) for x in xs])
        self.play(ReplacementTransform(field, short), run_time=1.2)
        self.caption("Its molecules polarize and cancel half of E.", wait=1.0)
        new = [T(s, 26, HI) for s in ("12 μC", "6 μF", "2 V", "12 μJ")]
        for i, m in enumerate(new):
            m.move_to([cells[0][2].get_center()[0], cells[i + 1][1].get_center()[1], 0])
        self.play(Write(new[0]), Write(new[1]))
        self.caption("C = κε₀A/d doubles: 3 μF → 6 μF.", color=HI, wait=1.0)
        self.play(Write(new[2]), Write(new[3]))
        self.caption("V = Q/C halves, and so does U = Q²/2C.", color=HI, wait=1.6)
        self.ending("Is Q or V held fixed in your problem?")
