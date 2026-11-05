import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "psych-bystander-effect",
    "title": "The bystander effect and diffusion of responsibility",
    "courses": ["AP Psychology"],
    "unit": "Psych 4: Social Psychology and Personality",
    "ced_topics": ["4.3"],
    "concept": "The more people who witness an emergency, the less likely any one of them is to help, because responsibility is spread across the group (diffusion of responsibility)",
    "description": "A person in need is shown with one witness who carries 100% of the responsibility, then two witnesses splitting it 50% each, then five splitting it 20% each. Beside them, bars from Darley and Latané's 1968 seizure study grow: 85% helped when they believed they were the only listener, 62% with one other, 31% with four others.",
    "tags": ["bystander effect", "diffusion of responsibility", "Darley and Latane", "prosocial behavior", "helping behavior", "Kitty Genovese", "group size", "altruism", "social psychology", "emergency intervention"],
    "aliases": ["why don't people help when others are around", "what is diffusion of responsibility", "bystander effect example"],
    "example": "Darley & Latané (1968): helped by the end of the seizure 85% alone, 62% with 1 other, 31% with 4 others",
}


class PsychBystanderEffect(BoardScene):
    def construct(self):
        self.title("The bystander effect")
        victim = VGroup(Circle(radius=0.3, color=RED, stroke_width=4).set_fill(RED, 0.4),
                        T("needs help", 22, RED)).arrange(DOWN, buff=0.1).move_to([-3.6, 1.8, 0])
        self.play(FadeIn(victim))
        center = victim[0].get_center()

        def witnesses(n):
            g = VGroup()
            for k in range(n):
                ang = PI + 0.25 + k * (PI - 0.5) / max(n - 1, 1) if n > 1 else 3 * PI / 2
                p = center + 1.9 * np.array([np.cos(ang), np.sin(ang), 0])
                dot = Circle(radius=0.26, color=C1, stroke_width=3).set_fill(C1, 0.5).move_to(p)
                share = T(f"{100 // n}%", 22, HI).next_to(dot, DOWN, buff=0.08)
                g.add(VGroup(dot, share))
            return g
        ax = Axes(x_range=[0, 3, 1], y_range=[0, 100, 20], x_length=4.6, y_length=3.6,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": False, "include_ticks": False})
        ax.move_to([3.5, 0.1, 0])
        yl = T("% who helped", 22, GREY_A).next_to(ax.c2p(0, 100), UP, buff=0.12)
        ticks = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(0, v), LEFT, buff=0.1) for v in (20, 40, 60, 80, 100)])
        self.play(Create(ax), FadeIn(yl), FadeIn(ticks), run_time=0.8)
        data = [(1, 85, "alone"), (2, 62, "+1 other"), (3, 31, "+4 others")]
        prev = None
        caps = ["One witness: 100% of the responsibility.", "Two witnesses: each feels half of it.",
                "Five witnesses: each feels only a fifth."]
        for (x, v, lab), n, cap in zip(data, (1, 2, 5), caps):
            w = witnesses(n)
            if prev is None:
                self.play(LaggedStart(*[FadeIn(m) for m in w], lag_ratio=0.1), run_time=0.7)
            else:
                self.play(ReplacementTransform(prev, w), run_time=0.8)
            prev = w
            p0, p1 = ax.c2p(x - 0.65, 0), ax.c2p(x - 0.35 + 0.0, v)
            bar = Rectangle(width=1.0, height=p1[1] - p0[1], stroke_width=0, fill_color=C2, fill_opacity=0.8)
            bar.move_to([ax.c2p(x - 0.5, 0)[0], (p0[1] + p1[1]) / 2, 0])
            val = T(f"{v}%", SMALL, C2).next_to(bar, UP, buff=0.08)
            xl = T(lab, 22, GREY_A).next_to(ax.c2p(x - 0.5, 0), DOWN, buff=0.15)
            self.play(GrowFromEdge(bar, DOWN), FadeIn(val), FadeIn(xl), run_time=0.9)
            self.caption(cap, wait=1.0)
        src = T("Darley & Latané, 1968", 20, GREY_A).next_to(ax, DOWN, buff=0.6)
        self.play(FadeIn(src))
        self.caption("More bystanders, less chance any one helps.", color=HI, wait=1.2)
        self.caption("Diffusion of responsibility drives it.", color=HI, wait=1.2)
        self.ending("How many bystanders are in your scenario?")
