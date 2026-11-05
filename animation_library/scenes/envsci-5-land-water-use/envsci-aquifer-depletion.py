import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-aquifer-depletion",
    "title": "Aquifer depletion: cone of depression and saltwater intrusion",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 5: Land and Water Use",
    "ced_topics": ["5.5", "5.10"],
    "concept": "When groundwater is pumped faster than rain can recharge the aquifer, the water table falls in a cone of depression around the well, nearby shallow wells go dry, and near a coast salt water moves inland into the aquifer",
    "description": "A cross-section shows the ground, a blue aquifer above impermeable rock and the water table. A big irrigation well pumps hard while small recharge arrows soak in from rain: the water table sinks in a cone around the well, a nearby shallow well ends up above the water and goes dry, and a salt water wedge from the ocean on the right pushes inland toward the well.",
    "tags": ["aquifer depletion", "groundwater", "cone of depression", "water table", "saltwater intrusion", "recharge zone", "irrigation", "Ogallala Aquifer", "overpumping", "unsustainable water use"],
    "aliases": ["what is a cone of depression", "why do wells run dry", "what causes saltwater intrusion"],
    "example": "irrigation well pumping faster than recharge, coastal aquifer",
}


class EnvsciAquiferDepletion(BoardScene):
    def construct(self):
        self.title("Aquifer depletion")
        L, R = -6.4, 4.6
        surf, bottom, wt0 = 1.2, -2.2, 0.4
        xw, xs = -1.2, -3.4
        rock = Rectangle(width=R - L, height=0.4, stroke_width=0, fill_color=GREY_D, fill_opacity=1).move_to([(L + R) / 2, bottom - 0.2, 0])
        soil = Rectangle(width=R - L, height=surf - bottom, stroke_width=0, fill_color="#6b4a2b", fill_opacity=0.7).move_to([(L + R) / 2, (surf + bottom) / 2, 0])
        sea = Polygon([R, surf - 0.3, 0], [6.6, surf - 0.3, 0], [6.6, bottom - 0.4, 0], [R, bottom - 0.4, 0], stroke_width=0, fill_color=BLUE_D, fill_opacity=0.9)
        sea_l = T("ocean", 22, CHALK).move_to([5.6, 0.5, 0])
        depth = ValueTracker(0.0)

        def wt(x):
            return wt0 - depth.get_value() * np.exp(-((x - xw) / 1.6) ** 2) - 0.25 * depth.get_value()

        def water():
            xs_ = np.linspace(L, R, 80)
            pts = [[x, wt(x), 0] for x in xs_] + [[R, bottom, 0], [L, bottom, 0]]
            return Polygon(*pts, stroke_color=C1, stroke_width=3, fill_color=BLUE_C, fill_opacity=0.65)

        aq = always_redraw(water)
        rock_l = T("impermeable rock", 20, GREY_A).move_to(rock)
        self.play(FadeIn(soil), FadeIn(rock), FadeIn(rock_l), FadeIn(sea), FadeIn(sea_l), FadeIn(aq), run_time=1)
        wt_l = T("water table", 22, C1).move_to([-5.2, wt0 + 0.25, 0])
        self.play(FadeIn(wt_l), run_time=0.4)
        self.caption("An aquifer: groundwater held in rock and sand.", color=C1, wait=0.4)

        big = Rectangle(width=0.22, height=surf - bottom + 0.2, stroke_color=CHALK, fill_color=GREY_B, fill_opacity=1).move_to([xw, (surf + bottom) / 2 + 0.1, 0])
        small = Rectangle(width=0.14, height=surf - 0.0 + 0.2, stroke_color=CHALK, fill_color=GREY_B, fill_opacity=1).move_to([xs, surf / 2 + 0.1, 0])
        bl = T("irrigation well", 22, CHALK).move_to([xw, surf + 0.5, 0])
        sl = T("shallow well", 22, CHALK).move_to([xs - 0.4, surf + 0.5, 0])
        self.play(FadeIn(big), FadeIn(small), FadeIn(bl), FadeIn(sl), run_time=0.6)
        pump = Arrow([xw + 0.3, surf + 0.1, 0], [xw + 1.4, surf + 0.1, 0], buff=0, color=C1, stroke_width=7)
        rain = VGroup(*[Arrow([x, surf + 0.6, 0], [x, surf - 0.1, 0], buff=0, color=C2, stroke_width=3,
                              max_tip_length_to_length_ratio=0.3) for x in (1.6, 2.6, 3.6)])
        rec = T("recharge", 22, C2).move_to([2.6, surf + 0.85, 0])
        self.play(GrowArrow(pump), LaggedStart(*[GrowArrow(r) for r in rain], lag_ratio=0.2), FadeIn(rec), run_time=0.8)
        self.caption("Pumping out faster than rain recharges it...", wait=0.2)
        wedge_x = ValueTracker(R - 0.1)
        wedge = always_redraw(lambda: Polygon([R, bottom, 0], [R, wt(R) - 0.05, 0], [wedge_x.get_value(), bottom, 0],
                                              stroke_width=0, fill_color=TEAL_E, fill_opacity=0.95))
        self.add(wedge)
        self.play(depth.animate.set_value(1.0), wedge_x.animate.set_value(1.5), run_time=2.5)
        cone = T("cone of depression", 24, HI).move_to([xw + 2.0, -0.45, 0])
        self.play(FadeIn(cone), run_time=0.4)
        self.caption("...drops the water table in a cone around the well.", color=HI, wait=0.4)
        self.play(depth.animate.set_value(1.6), wedge_x.animate.set_value(0.3), run_time=1.6)
        dry = T("dry!", MID, RED_C).next_to(small, RIGHT, buff=0.15).shift(DOWN * 0.1)
        self.play(FadeIn(dry, scale=1.4), Indicate(small, color=RED_C), run_time=0.8)
        self.caption("Shallow wells go dry.", color=RED_C, wait=0.4)
        salt = T("salt water", 22, CHALK).move_to([3.4, -1.85, 0])
        self.play(FadeIn(salt), run_time=0.4)
        self.caption("Near coasts, salt water seeps into the aquifer.", color=TEAL_B, wait=1.4)
        self.ending("Is withdrawal bigger than recharge in your case?")
