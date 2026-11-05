import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "psych-classical-conditioning",
    "title": "Classical conditioning: acquisition, extinction, spontaneous recovery",
    "courses": ["AP Psychology"],
    "unit": "Psych 3: Development and Learning",
    "ced_topics": ["3.7"],
    "concept": "Pairing a neutral stimulus with an unconditioned stimulus makes it a conditioned stimulus that triggers a conditioned response (acquisition); presenting the CS alone weakens the response (extinction), and after a rest the response can briefly return (spontaneous recovery)",
    "description": "Pavlov's setup is labelled: tone (NS) + food (UCS) → salivation (UCR), then tone (CS) → salivation (CR). Below, a graph of CR strength over trials rises during tone-plus-food pairings (acquisition), falls when the tone is presented alone (extinction), and after a rest pause jumps partway back up (spontaneous recovery) before fading again.",
    "tags": ["classical conditioning", "Pavlov", "neutral stimulus", "unconditioned stimulus", "conditioned stimulus", "conditioned response", "acquisition", "extinction", "spontaneous recovery", "UCS UCR CS CR"],
    "aliases": ["how do I label UCS UCR CS CR", "what is spontaneous recovery", "what is extinction in classical conditioning"],
    "example": "Pavlov's dogs: tone paired with food; salivation to the tone alone",
}


class PsychClassicalConditioning(BoardScene):
    def construct(self):
        self.title("Classical conditioning")
        before = VGroup(T("tone (NS)", SMALL, GREY_A), T("+", SMALL), T("food (UCS)", SMALL, C3), T("→", SMALL),
                        T("salivation (UCR)", SMALL, C3)).arrange(RIGHT, buff=0.2).move_to([0, 2.45, 0])
        after = VGroup(T("tone (CS)", SMALL, C1), T("→", SMALL), T("salivation (CR)", SMALL, C1)).arrange(RIGHT, buff=0.2)
        after.move_to([0, 1.85, 0])
        self.play(FadeIn(before), run_time=0.8)
        self.caption("Pair a neutral tone with food again and again.", wait=0.5)

        ax = Axes(x_range=[0, 22, 2], y_range=[0, 10, 2], x_length=10.5, y_length=3.0,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.16,
                               "include_ticks": False})
        ax.move_to([0.3, -0.75, 0])
        yl = T("strength of CR", 22, GREY_A).next_to(ax.c2p(0, 10), RIGHT, buff=0.15)
        xl = T("trials", 22, GREY_A).next_to(ax.c2p(22, 0), RIGHT, buff=0.25)
        self.play(Create(ax), FadeIn(yl), FadeIn(xl), run_time=0.8)
        acq = ax.plot(lambda x: 9 * (1 - np.exp(-x / 2.2)), x_range=[0.3, 8], color=C2, stroke_width=5)
        ext = ax.plot(lambda x: 9 * (1 - np.exp(-8 / 2.2)) * np.exp(-(x - 8) / 1.6), x_range=[8, 14.5], color=C3, stroke_width=5)
        sr = ax.plot(lambda x: 5 * np.exp(-(x - 17) / 1.4), x_range=[17, 21.5], color=HI, stroke_width=5)
        gap = DashedLine(ax.c2p(14.5, 0.3), ax.c2p(17, 0.3), color=GREY_A, stroke_width=2)
        rest = T("rest", 20, GREY_A).next_to(gap, UP, buff=0.05)
        labs = VGroup(T("acquisition", 22, C2).move_to(ax.c2p(4, -1.3)),
                      T("extinction", 22, C3).move_to(ax.c2p(11.2, -1.3)),
                      T("spontaneous recovery", 22, HI).move_to(ax.c2p(19, -1.3)))
        divs = VGroup(*[DashedLine(ax.c2p(x, 0), ax.c2p(x, 10), color=GREY_D, stroke_width=1.5) for x in (8, 14.5, 17)])
        self.play(Create(acq), FadeIn(labs[0]), run_time=1.6)
        self.play(FadeIn(after), run_time=0.6)
        self.caption("Acquisition: the tone alone now brings a CR.", color=C2, wait=1.0)
        self.play(Create(divs[0]), Create(ext), FadeIn(labs[1]), run_time=1.6)
        self.caption("Extinction: tone without food, CR fades.", color=C3, wait=1.0)
        self.play(Create(divs[1:]), Create(gap), FadeIn(rest), run_time=0.8)
        self.play(Create(sr), FadeIn(labs[2]), run_time=1.4)
        self.caption("After a rest, the CR briefly returns, weaker.", color=HI, wait=1.4)
        self.caption("Extinction weakens the link; it doesn't erase it.", wait=1.4)
        self.ending("In your example, what is the CS and what is the UCS?")
