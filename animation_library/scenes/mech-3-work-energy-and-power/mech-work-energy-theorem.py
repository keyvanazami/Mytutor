import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-work-energy-theorem",
    "title": "The work-energy theorem: net work equals the change in kinetic energy",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 3: Work, Energy, and Power",
    "ced_topics": ["3.1", "3.2"],
    "concept": "Each force does work W = F d cosθ; positive work from forces along the motion and negative work from forces against it add up to the net work, which equals ΔK",
    "description": "A 2 kg box moving at 2 m/s (K = 4 J) is pushed 12 N forward for 4 m while 4 N of friction acts backward. As it slides, bars fill: the push does +48 J, friction does −16 J, and the kinetic-energy bar grows by the 32 J of net work from 4 J to 36 J, so the box ends at 6 m/s.",
    "tags": ["work-energy theorem", "net work", "change in kinetic energy", "W = Fd cos theta", "negative work", "work done by friction", "kinetic energy ½mv²", "final speed from work", "work by a force"],
    "aliases": ["what is the work-energy theorem", "can work be negative", "how do I find the final speed using work"],
    "example": "2 kg box at 2 m/s, push 12 N, friction 4 N over 4 m: +48 J, −16 J, W_net = 32 J, K 4 → 36 J, v = 6 m/s",
}


class MechWorkEnergyTheorem(BoardScene):
    def construct(self):
        self.title("Net work = change in kinetic energy")
        fl = Line([-6.4, 0.9, 0], [6.4, 0.9, 0], color=GREY_B, stroke_width=3)
        xs, xe = -4.2, 1.6      # 4 m of travel
        d = ValueTracker(0)
        crate = always_redraw(lambda: block(1.2, 0.8, "2 kg", C1).move_to([xs + (xe - xs) * d.get_value() / 4, 1.3, 0]))
        push = always_redraw(lambda: vec(crate.get_right(), crate.get_right() + RIGHT * 1.2, C2, "12 N", 24, label_dir=UP))
        fric = always_redraw(lambda: vec(crate.get_left(), crate.get_left() + LEFT * 0.7, C4, "4 N", 24, label_dir=LEFT))
        marks = VGroup(Line([xs, 0.75, 0], [xs, 1.05, 0], color=GREY_A), Line([xe, 0.75, 0], [xe, 1.05, 0], color=GREY_A),
                       T("d = 4 m", 24, GREY_A).move_to([(xs + xe) / 2, 0.55, 0]))
        self.play(Create(fl), FadeIn(crate), FadeIn(marks), run_time=0.9)
        self.play(FadeIn(push), FadeIn(fric))
        # bars
        z, sc = -2.4, 0.085
        rows = {"push": (-0.4, C2), "friction": (-1.25, C4), "K": (-2.1, HI)}
        names = VGroup(*[T(("W " + n) if n != "K" else "K", SMALL, c).move_to([-5.4, y, 0]) for n, (y, c) in rows.items()])
        zero = Line([z, 0.0, 0], [z, -2.5, 0], color=GREY_B, stroke_width=2)

        def hbar(y, val, col):
            w = max(abs(val) * sc, 0.001)
            r = Rectangle(width=w, height=0.5, stroke_width=0, fill_color=col, fill_opacity=0.75)
            r.move_to([z + np.sign(val or 1) * w / 2, y, 0])
            t = T((f"{val:+.0f} J" if col != HI else f"{val:.0f} J").replace("-", "−"), 24, col)
            t.next_to(r, RIGHT if val >= 0 else LEFT, buff=0.12) if col != C4 else t.next_to([z, y, 0], RIGHT, buff=0.12)
            return VGroup(r, t)

        bars = always_redraw(lambda: VGroup(hbar(rows["push"][0], 12 * d.get_value(), C2),
                                             hbar(rows["friction"][0], -4 * d.get_value(), C4),
                                             hbar(rows["K"][0], 4 + 8 * d.get_value(), HI)))
        self.play(FadeIn(names), Create(zero), FadeIn(bars))
        self.caption("Start: K = ½ (2)(2²) = 4 J.", wait=1.0)
        self.caption("Push along the motion: positive work.", wait=0.2)
        self.play(d.animate.set_value(4), run_time=3.2, rate_func=linear)
        self.caption("Push +48 J, friction −16 J: net work 32 J.", wait=1.6)
        panel = side_panel(T("W_net = ΔK", MID, HI), T("4 J + 32 J = 36 J", SMALL), T("½ (2) v² = 36", SMALL),
                           T("v = 6 m/s", SMALL, HI), center_x=4.6, width=3.4, top=0.0, buff=0.25)
        self.play(Write(panel), run_time=1.4)
        self.caption("K grows by exactly the net work: 4 → 36 J.", wait=1.6)
        self.caption("So the box ends at 6 m/s.", wait=1.2)
        self.ending("Which forces do positive or negative work on yours?")
