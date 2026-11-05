import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-c-rotational-inertia-integral",
    "title": "Rotational inertia by integration: a rod about its end",
    "courses": ["AP Physics C: Mechanics"],
    "unit": "Mech 5: Torque and Rotational Dynamics",
    "ced_topics": ["5.4"],
    "concept": "For a continuous object, slice it into pieces dm at distance r from the axis and add r² dm with an integral, I = ∫ r² dm; for a uniform rod dm = (M/L) dx",
    "description": "A uniform 1 kg, 1 m rod pivots at its left end. It is cut into 10 slices of 0.1 kg; each slice lights up and a bar of height x² dm rises under it, farther slices contributing much more. The running sum reaches 0.3325 kg·m², close to the integral ∫₀ᴸ x² (M/L) dx = ML²/3 = 0.333 kg·m². Moving the axis to the middle gives ML²/12 = 0.083 kg·m².",
    "tags": ["rotational inertia integral", "moment of inertia of a rod", "I = integral r squared dm", "dm = lambda dx", "ML squared over 3", "ML squared over 12", "continuous mass distribution", "linear mass density", "calculus moment of inertia", "physics C rotation"],
    "aliases": ["how do I find the moment of inertia of a rod by integration", "why is a rod about its end ML squared over 3", "what is dm in a moment of inertia integral"],
    "example": "uniform rod M = 1 kg, L = 1 m about one end: Σ over 10 slices = 0.3325, exact ML²/3 = 0.333 kg·m²; about the center ML²/12 = 0.083 kg·m²",
}


class MechCRotationalInertiaIntegral(BoardScene):
    def construct(self):
        self.title("I = ∫ r² dm for a rod")
        x0, Lw = -6.0, 6.0
        y = 1.6
        piv = Dot([x0, y, 0], color=CHALK, radius=0.1)
        axis_l = DashedLine([x0, y + 0.8, 0], [x0, y - 0.8, 0], color=GREY_A, stroke_width=2)
        slices = VGroup(*[Rectangle(width=Lw / 10, height=0.4, stroke_color=BOARD, stroke_width=2, fill_color=C1, fill_opacity=0.5)
                          .move_to([x0 + Lw * (i + 0.5) / 10, y, 0]) for i in range(10)])
        lab = T("M = 1 kg, L = 1 m", SMALL, C1).next_to(slices, RIGHT, buff=0.4)
        self.play(FadeIn(slices), FadeIn(piv), Create(axis_l), FadeIn(lab), run_time=0.9)
        self.caption("Cut the rod into slices of mass dm = (M/L) dx.", wait=1.2)
        base = -2.3
        hsc = 3.0  # screen height for x² = 1
        bars = VGroup()
        total = 0.0
        tot = T("Σ x² dm = 0.0000", SMALL, HI).move_to([3.6, 0.2, 0])
        self.play(FadeIn(tot))
        self.caption("Each slice adds x² dm: far slices count most.", wait=0.2)
        for i in range(10):
            xm = (i + 0.5) / 10
            total += 0.1 * xm * xm
            h = max(hsc * xm * xm, 0.02)
            b = Rectangle(width=Lw / 10, height=h, stroke_color=BOARD, stroke_width=2, fill_color=C3, fill_opacity=0.6)
            b.move_to([x0 + Lw * xm, base + h / 2, 0])
            bars.add(b)
            new = T(f"Σ x² dm = {total:.4f}", SMALL, HI).move_to(tot)
            self.play(slices[i].animate.set_fill(HI, 0.8), FadeIn(b, shift=UP * 0.2), Transform(tot, new), run_time=0.35)
        curve = FunctionGraph(lambda s: base + hsc * ((s - x0) / Lw) ** 2, x_range=[x0, x0 + Lw], color=C3, stroke_width=4)
        self.play(Create(curve), run_time=0.8)
        panel = side_panel(T("I = ∫₀ᴸ x² (M/L) dx", SMALL), T("= ML²/3 ≈ 0.333 kg·m²", SMALL, HI),
                           center_x=3.6, width=5.2, top=-0.4, buff=0.25)
        self.play(Write(panel), run_time=1.2)
        self.caption("Thinner slices: the sum becomes ∫ x² dm = ML²/3.", wait=1.8)
        mid = Dot([x0 + Lw / 2, y, 0], color=CHALK, radius=0.1)
        ax2 = DashedLine([x0 + Lw / 2, y + 0.8, 0], [x0 + Lw / 2, y - 0.8, 0], color=HI, stroke_width=2)
        c2 = T("axis at center: ML²/12 ≈ 0.083", SMALL, C2).move_to([3.6, -2.1, 0])
        self.play(FadeOut(piv), FadeOut(axis_l), FadeIn(mid), Create(ax2), Write(c2))
        self.caption("Axis in the middle: mass is closer, I = ML²/12.", wait=1.8)
        self.ending("What is r for each piece dm in your object?")
