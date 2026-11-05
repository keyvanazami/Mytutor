import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-rotational-inertia",
    "title": "Rotational inertia depends on where the mass is",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 5: Torque and Rotational Dynamics",
    "ced_topics": ["5.4", "5.6"],
    "concept": "Rotational inertia I = Σmr² grows with the square of the distance from the axis, so the same mass spread farther out is harder to spin up; Newton's second law for rotation is α = τ_net / I",
    "description": "Two rods each carry two 1 kg masses, one with the masses 0.2 m from the axis and one with them 0.4 m out. I is 2(1)(0.2²) = 0.08 kg·m² versus 2(1)(0.4²) = 0.32 kg·m², four times larger. The same 0.8 N·m torque is applied to both and they spin up side by side: α = 10 rad/s² for the compact rod, only 2.5 rad/s² for the spread-out one.",
    "tags": ["rotational inertia", "moment of inertia", "I = sum m r squared", "angular acceleration", "tau = I alpha", "Newton's second law rotation", "mass distribution", "spinning", "rotational dynamics"],
    "aliases": ["why is it harder to spin with mass far from the axis", "what is moment of inertia", "how do I use torque equals I alpha"],
    "example": "two 1 kg masses at 0.2 m (I = 0.08 kg·m²) vs 0.4 m (I = 0.32 kg·m²), τ = 0.8 N·m: α = 10 vs 2.5 rad/s²",
}


class MechRotationalInertia(BoardScene):
    def construct(self):
        self.title("Same mass, different rotational inertia")
        ca, cb = np.array([-3.4, 0.6, 0]), np.array([2.6, 0.6, 0])
        sc = 3.5  # screen units per metre
        t = ValueTracker(0)

        def rig(c, r, alpha, col):
            def f():
                th = 0.5 * alpha * t.get_value() ** 2
                u = np.array([np.cos(th), np.sin(th), 0])
                rod = Line(c - u * 1.6, c + u * 1.6, color=GREY_A, stroke_width=5)
                m1 = Dot(c + u * r * sc, color=col, radius=0.24)
                m2 = Dot(c - u * r * sc, color=col, radius=0.24)
                return VGroup(rod, m1, m2, Dot(c, color=CHALK, radius=0.08))
            return always_redraw(f)

        A = rig(ca, 0.2, 10, C2)
        B = rig(cb, 0.4, 2.5, C3)
        la = VGroup(T("masses at 0.2 m", SMALL, C2), T("I = 2(1)(0.2²) = 0.08", SMALL, C2)).arrange(DOWN, buff=0.12).move_to([ca[0], -2.25, 0])
        lb = VGroup(T("masses at 0.4 m", SMALL, C3), T("I = 2(1)(0.4²) = 0.32", SMALL, C3)).arrange(DOWN, buff=0.12).move_to([cb[0], -2.25, 0])
        self.play(FadeIn(A), FadeIn(B), run_time=0.8)
        self.caption("Each rod: two 1 kg masses, same total mass.", wait=0.4)
        self.play(FadeIn(la), FadeIn(lb))
        self.caption("I = Σ m r²: double r, four times the I.", wait=1.6)
        arcs = VGroup(*[CurvedArrow(c + np.array([1.2, 1.2, 0]), c + np.array([-1.2, 1.2, 0]), color=HI, angle=PI / 2.4) for c in (ca, cb)])
        tl = VGroup(*[T("τ = 0.8 N·m", 24, HI).move_to(c + UP * 2.15) for c in (ca, cb)])
        self.play(Create(arcs), FadeIn(tl))
        self.caption("Apply the same torque to both.", wait=0.2)
        self.play(t.animate.set_value(1.6), run_time=3.2, rate_func=linear)
        al = VGroup(T("α = 0.8 / 0.08 = 10 rad/s²", 24, C2).move_to(ca + DOWN * 2.05),
                    T("α = 0.8 / 0.32 = 2.5 rad/s²", 24, C3).move_to(cb + DOWN * 2.05))
        self.play(FadeIn(al))
        self.caption("α = τ / I: the spread-out rod spins up 4× slower.", wait=0.2)
        self.play(t.animate.set_value(2.2), run_time=1.6, rate_func=linear)
        self.wait(0.8)
        self.ending("How far from the axis is the mass in your problem?")
