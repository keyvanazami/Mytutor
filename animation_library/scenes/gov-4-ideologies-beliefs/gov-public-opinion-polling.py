import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "gov-public-opinion-polling",
    "title": "Measuring public opinion: random samples and margin of error",
    "courses": ["AP United States Government and Politics"],
    "unit": "Gov 4: American Political Ideologies and Beliefs",
    "ced_topics": ["4.5", "4.6"],
    "concept": "A scientific poll draws a random, representative sample so every person in the population has an equal chance to be chosen; its result is an estimate with a margin of error (about ±3 points for 1,000 people), while non-random samples such as opt-in online polls can be biased no matter how large",
    "description": "A population of 400 dots, 55% of them supporting a proposed policy, fills the left side. Forty dots are picked at random from all over the grid and the sample estimate is shown with its margin of error (about ±16 points for only 40 people) as an interval that covers the true 55%. Then a second sample is taken only from one corner of the grid (a group that differs from the rest): its estimate lands far from 55%, showing sampling bias. A note gives the rule of thumb: 1,000 random respondents give about ±3 points.",
    "tags": ["public opinion polls", "random sample", "representative sample", "margin of error", "sampling error", "sampling bias", "scientific poll", "opt-in poll", "evaluating poll data", "survey question wording"],
    "aliases": ["what makes a poll reliable", "what is margin of error in a poll", "why are random samples important in polling"],
    "example": "population 55% support; random sample estimate with ±3 points for 1,000 people; a biased corner sample far off",
}


class GovPublicOpinionPolling(BoardScene):
    def construct(self):
        self.title("How polls measure opinion")
        rng = np.random.default_rng(11)
        cols, rows, gap = 20, 20, 0.22
        ox, oy = -3.6, 0.2
        support = np.zeros(cols * rows, dtype=bool)
        # 55% support overall; the top-right corner leans strongly against
        corner = [(r, c) for r in range(rows) for c in range(cols) if r < 8 and c >= 12]
        idx = lambda r, c: r * cols + c
        for r, c in corner:
            support[idx(r, c)] = rng.random() < 0.12
        rest = [idx(r, c) for r in range(rows) for c in range(cols) if not (r < 8 and c >= 12)]
        need = 220 - int(support.sum())
        support[rng.choice(rest, size=need, replace=False)] = True
        dots = VGroup(*[Dot([ox + (c - 9.5) * gap, oy + (9.5 - r) * gap, 0], radius=0.07,
                            color=C2 if support[idx(r, c)] else C3) for r in range(rows) for c in range(cols)])
        key = VGroup(VGroup(Dot(color=C2), T("support", 22, C2)).arrange(RIGHT, buff=0.1),
                     VGroup(Dot(color=C3), T("oppose", 22, C3)).arrange(RIGHT, buff=0.1)).arrange(RIGHT, buff=0.4)
        key.next_to(dots, DOWN, buff=0.2)
        self.play(FadeIn(dots), FadeIn(key), run_time=1)
        truth = T("true support: 55%", SMALL, CHALK).move_to([3.4, 2.4, 0])
        self.play(FadeIn(truth))
        self.caption("Everyone's view: 55% support (we never see this).", wait=0.8)

        ax_l, ax_r = 1.0, 5.8
        scale_line = Line([ax_l, 0.9, 0], [ax_r, 0.9, 0], color=GREY_B, stroke_width=2)
        def xp(p):
            return ax_l + (p - 20) / 60 * (ax_r - ax_l)
        ticks = VGroup(*[T(f"{p}%", 20, GREY_A).next_to([xp(p), 0.9, 0], DOWN, buff=0.1) for p in (20, 40, 60, 80)])
        true_mark = DashedLine([xp(55), 1.9, 0], [xp(55), 0.9, 0], color=CHALK, stroke_width=2)
        self.play(Create(scale_line), FadeIn(ticks), Create(true_mark), run_time=0.6)

        pick = rng.choice(cols * rows, size=40, replace=False)
        ring = VGroup(*[Circle(radius=0.11, color=HI, stroke_width=3).move_to(dots[i]) for i in pick])
        self.play(LaggedStart(*[Create(c) for c in ring], lag_ratio=0.02), run_time=1)
        est = 100 * support[pick].mean()
        self.caption("Random sample: anyone could be picked.", color=HI, wait=0.4)
        e1 = Dot([xp(est), 1.5, 0], radius=0.1, color=HI)
        moe = 100 / np.sqrt(len(pick))
        bar1 = Line([xp(est - moe), 1.5, 0], [xp(est + moe), 1.5, 0], color=HI, stroke_width=6)
        l1 = T(f"random 40: {est:.0f}% ± {moe:.0f}", 24, HI).next_to(bar1, UP, buff=0.1)
        self.play(FadeIn(e1), Create(bar1), FadeIn(l1))
        self.caption("Estimate ± margin of error covers the true 55%.", color=HI, wait=1.0)
        self.play(FadeOut(ring))

        cpick = [idx(r, c) for r, c in corner][::2][:40]
        ring2 = VGroup(*[Circle(radius=0.11, color=RED, stroke_width=3).move_to(dots[i]) for i in cpick])
        self.play(LaggedStart(*[Create(c) for c in ring2], lag_ratio=0.02), run_time=0.8)
        est2 = 100 * support[cpick].mean()
        e2 = Dot([xp(est2), 0.0, 0], radius=0.1, color=RED)
        l2 = T(f"one corner only: {est2:.0f}%", 24, RED).next_to(e2, DOWN, buff=0.12)
        if l2.get_left()[0] < 0.6:
            l2.shift(RIGHT * (0.6 - l2.get_left()[0]))
        self.play(FadeIn(e2), FadeIn(l2))
        self.caption("A non-random sample can be badly biased.", color=RED, wait=1.0)
        note = VGroup(T("bigger random sample, smaller margin:", 24, CHALK),
                      T("1,000 people → about ±3 points", 24, CHALK)).arrange(DOWN, buff=0.1).move_to([3.4, -1.5, 0])
        self.play(FadeIn(note))
        self.caption("Check how the sample was chosen, then its size.", wait=1.2)
        self.ending("Is the poll in your question random and large enough?")
