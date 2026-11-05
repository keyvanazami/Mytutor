import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-ppc-opportunity-cost",
    "title": "The production possibilities curve and increasing opportunity cost",
    "courses": ["AP Microeconomics", "AP Macroeconomics"],
    "unit": "Micro 1: Basic Economic Concepts",
    "ced_topics": ["1.1", "1.2", "1.3"],
    "concept": "A bowed-out PPC shows the most an economy can make with its resources; moving along it, each extra unit of one good costs more and more of the other (increasing opportunity cost), points inside are inefficient, points outside are unattainable until the curve shifts out",
    "description": "A pizzas-versus-robots PPC through (0, 9), (2, 8), (4, 5), (6, 0): stepping right 2 pizzas at a time, the robots given up grow 1, 3, 5; a dot inside is marked inefficient, one outside unattainable, and then more resources shift the whole curve out so that point becomes reachable.",
    "tags": ["production possibilities curve", "PPC", "PPF", "opportunity cost", "increasing opportunity cost", "bowed out PPC", "efficient inefficient unattainable", "economic growth shifts PPC", "scarcity", "trade-off"],
    "aliases": ["why is the PPC bowed out", "how to find opportunity cost on a PPC", "what shifts the PPC outward"],
    "example": "pizzas vs robots: (0, 9), (2, 8), (4, 5), (6, 0); costs 1, 3, 5 robots per 2 pizzas",
}


class EconPpcOpportunityCost(BoardScene):
    def construct(self):
        self.title("PPC and opportunity cost")
        ax, labs = econ_axes("Pizzas", "Robots", x_len=6.0, y_len=4.4)
        VGroup(ax, labs).shift(LEFT * 3.0 + DOWN * 0.1)
        f = lambda x: 9 - x * x / 4
        ppc = ax.plot(f, x_range=[0, 6], color=C1, stroke_width=5)
        self.play(Create(ax), FadeIn(labs), run_time=0.8)
        self.play(Create(ppc), run_time=1.2)
        pts = VGroup(*[Dot(ax.c2p(x, f(x)), color=C1, radius=0.08) for x in (0, 2, 4, 6)])
        nums = VGroup(*[T(str(int(f(y))), 20, GREY_A).next_to(ax.c2p(0, f(y)), LEFT, buff=0.25) for y in (0, 2, 4)])
        self.play(FadeIn(pts), FadeIn(nums))
        self.caption("Every point on the curve uses all resources fully.", wait=1.2)

        steps, texts = VGroup(), []
        for i, x in enumerate((0, 2, 4)):
            a, b = ax.c2p(x, f(x)), ax.c2p(x + 2, f(x))
            c = ax.c2p(x + 2, f(x + 2))
            h = Arrow(a, b, buff=0, color=C2, stroke_width=4, max_tip_length_to_length_ratio=0.15)
            v = Arrow(b, c, buff=0, color=C3, stroke_width=4, max_tip_length_to_length_ratio=0.15)
            steps.add(VGroup(h, v))
            texts.append(T(f"+2 pizzas costs {2 * i + 1} robot{'s' if i else ''}", SMALL, C3))
        head = T("Moving right along the PPC:", SMALL, C2)
        panel = side_panel(head, *texts, center_x=3.9, width=5.2)
        self.play(Write(panel[0]))
        for i in range(3):
            self.play(GrowArrow(steps[i][0]), run_time=0.5)
            self.play(GrowArrow(steps[i][1]), Write(panel[i + 1]), run_time=0.7)
        self.caption("Each 2 pizzas cost more robots: 1, then 3, then 5.", color=C3, wait=1.4)

        inside = Dot(ax.c2p(2, 4), color=C4, radius=0.1)
        il = T("inefficient", 22, C4).next_to(inside, DOWN, buff=0.1)
        out = Dot(ax.c2p(5.5, 7), color=HI, radius=0.1)
        ol = T("unattainable", 22, HI).next_to(out, UP, buff=0.1)
        self.play(FadeOut(steps), FadeIn(inside), Write(il), FadeIn(out), Write(ol))
        self.caption("Inside wastes resources; outside can't be made yet.", wait=1.3)
        g = lambda x: 9.6 - x * x / 6.4
        ppc2 = ax.plot(g, x_range=[0, 7.84], color=C2, stroke_width=5)
        note = T("more resources or better technology", SMALL, C2)
        self.play(ReplacementTransform(ppc.copy(), ppc2), ppc.animate.set_stroke(opacity=0.35),
                  FadeOut(panel), run_time=1.5)
        note2 = side_panel(T("Growth: the PPC shifts out", SMALL, C2), note, center_x=3.9, width=5.2)
        self.play(Write(note2), Indicate(out, color=C2))
        self.caption("Growth shifts the curve out; that point is now possible.", color=C2, wait=1.5)
        self.ending("What do you give up to get one more unit in your problem?")
