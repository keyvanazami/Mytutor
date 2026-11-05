import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-incline-friction",
    "title": "Forces on an incline with friction",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 2: Force and Translational Dynamics",
    "ced_topics": ["2.5", "2.7"],
    "concept": "On an incline, split the weight into a part along the slope (mg sinθ) and a part into the slope (mg cosθ); the normal force balances the second, friction μN opposes sliding, and the leftover along the slope gives the acceleration",
    "description": "A 4 kg block on a 30° ramp: the 40 N weight arrow splits into 20 N down the slope and 34.6 N into the slope. The normal force grows to 34.6 N to balance, kinetic friction 0.25 × 34.6 = 8.7 N points up the slope, and the block slides down with a = (20 − 8.7)/4 ≈ 2.8 m/s².",
    "tags": ["inclined plane", "ramp forces", "mg sin theta", "mg cos theta", "normal force on incline", "kinetic friction", "coefficient of friction", "tilted axes", "block sliding down ramp", "friction force μN"],
    "aliases": ["how do I resolve gravity on a ramp", "why is the normal force mg cos theta", "how do I find acceleration down an incline with friction"],
    "example": "4 kg block, 30° ramp, μk = 0.25, g = 10 m/s²: along 20 N, normal 34.6 N, friction 8.7 N, a ≈ 2.8 m/s²",
}


class MechInclineFriction(BoardScene):
    def construct(self):
        self.title("Block on a ramp with friction")
        th = 30 * DEGREES
        A, B = np.array([-6.3, -2.5, 0]), np.array([1.0, -2.5, 0])
        C = B + UP * 7.3 * np.tan(th)
        ramp = Polygon(A, B, C, stroke_color=GREY_B, stroke_width=3, fill_color=GREY_D, fill_opacity=0.35)
        ang = T("30°", SMALL, GREY_A).move_to(A + np.array([1.2, 0.25, 0]))
        u = np.array([np.cos(th), np.sin(th), 0])      # up the slope
        n = np.array([-np.sin(th), np.cos(th), 0])     # out of the slope
        p0 = A + u * 5.6
        crate = block(1.3, 0.8, "4 kg", C1).rotate(th).move_to(p0 + n * 0.4)
        self.play(Create(ramp), FadeIn(ang), FadeIn(crate), run_time=1.0)
        c = crate.get_center()
        s = 0.05
        W = vec(c, c + DOWN * 40 * s, C4, "mg = 40 N", SMALL, label_dir=LEFT)
        self.play(GrowArrow(W[0]), FadeIn(W[1]))
        self.caption("Tilt your axes: along and into the slope.", wait=0.4)
        par = vec(c, c - u * 20 * s, C4, "20 N", SMALL, label_dir=LEFT)
        perp = vec(c, c - n * 34.6 * s, C4, "34.6 N", SMALL, label_dir=RIGHT)
        par[0].set_stroke(opacity=0.9)
        self.play(TransformFromCopy(W[0], par[0]), TransformFromCopy(W[0], perp[0]), FadeIn(par[1]), FadeIn(perp[1]), run_time=1.2)
        self.play(FadeOut(W))
        self.caption("mg sin30° = 20 N along, mg cos30° = 34.6 N in.", wait=1.6)
        N = vec(c, c + n * 34.6 * s, C2, "N = 34.6 N", SMALL, label_dir=LEFT)
        self.play(GrowArrow(N[0]), FadeIn(N[1]))
        self.caption("The normal force balances the part into the slope.", wait=1.4)
        fr = vec(c + u * 0.7, c + u * (0.7 + 8.7 * s * 2), HI, "f = μN = 8.7 N", SMALL, label_dir=RIGHT)
        fr[1].shift(UP * 0.35)
        self.play(GrowArrow(fr[0]), FadeIn(fr[1]))
        self.caption("Kinetic friction = μN, pointing up the slope.", wait=1.4)
        panel = side_panel(T("f = 0.25 × 34.6", MID), T("ΣF = 20 − 8.7", MID), T("= 11.3 N down", MID, HI), T("a = 11.3 / 4", MID),
                           T("≈ 2.8 m/s²", MID, HI), center_x=4.7, width=3.6, top=2.7)
        self.play(Write(panel), run_time=1.4)
        grp = VGroup(crate, par, perp, N, fr)
        self.play(grp.animate.shift(-u * 1.8), run_time=1.6, rate_func=rate_functions.ease_in_quad)
        self.caption("It slides down, speeding up at about 2.8 m/s².", wait=1.4)
        self.ending("Which way does friction point on your ramp?")
