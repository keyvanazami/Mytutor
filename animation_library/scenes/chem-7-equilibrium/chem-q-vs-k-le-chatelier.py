import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chem-q-vs-k-le-chatelier",
    "title": "Le Châtelier's principle with Q vs. K",
    "courses": ["AP Chemistry"],
    "unit": "Chem 7: Equilibrium",
    "ced_topics": ["7.2", "7.3", "7.9", "7.10"],
    "concept": "A disturbance changes the reaction quotient Q; if Q < K the forward reaction runs faster until Q = K again, and if Q > K the reverse reaction does, which is the Le Châtelier shift",
    "description": "For A ⇌ B with K = [B]/[A] = 2.0, a concentration-time graph starts flat at [A] = 1.0 M and [B] = 2.0 M while a Q marker sits on K; extra A is added so [A] jumps to 1.6 M and Q drops to 1.25 < K; the reaction shifts forward, [A] falls to 1.2 M and [B] rises to 2.4 M, and the Q marker slides back up to 2.0.",
    "tags": ["le chatelier's principle", "reaction quotient", "Q vs K", "equilibrium shift", "adding reactant", "shift right", "concentration vs time graph", "disturbing equilibrium", "direction of reaction", "equilibrium constant"],
    "aliases": ["which way will the equilibrium shift", "what happens when you add more reactant", "how to compare Q and K"],
    "example": "A ⇌ B, K = 2.0: add A ([A] 1.0 → 1.6 M), Q = 1.25 < K, new equilibrium 1.2 M A, 2.4 M B",
}


def cA(t):
    return 1.0 if t < 4 else 1.2 + 0.4 * np.exp(-(t - 4) * 1.1)


def cB(t):
    return 2.0 if t < 4 else 2.4 - 0.4 * np.exp(-(t - 4) * 1.1)


class ChemQVsKLeChatelier(BoardScene):
    def construct(self):
        self.title("Q vs. K: Le Châtelier")
        ax, ex = board_axes((0, 10, 2), (0, 3, 1), x_len=6.2, y_len=4.0, x_label="time", y_label="M", size=20)
        VGroup(ax, ex).shift(np.array([-6.1, -1.9, 0]) - ax.c2p(0, 0))
        for m in ex:
            if m.text.isdigit() and abs(m.get_y() - ax.c2p(0, 0)[1]) < 0.5:
                m.set_opacity(0)
        eq = T("A ⇌ B     K = [B]/[A] = 2.0", MID, HI).move_to([3.2, 2.45, 0])
        self.play(Create(ax), FadeIn(ex), Write(eq), run_time=1)
        t = ValueTracker(0.01)

        def curve(f, col):
            def build():
                tv = t.get_value()
                g = VGroup(ax.plot(f, x_range=[0, min(tv, 3.999)], color=col, stroke_width=4))
                if tv > 4:
                    g.add(DashedLine(ax.c2p(4, 1.0 if f is cA else 2.0), ax.c2p(4, f(4)), color=col, stroke_width=3))
                    g.add(ax.plot(f, x_range=[4, tv], color=col, stroke_width=4))
                return g
            return always_redraw(build)
        ca, cb = curve(cA, C1), curve(cB, C2)
        la = always_redraw(lambda: T("[A]", 26, C1).next_to(ax.c2p(t.get_value(), cA(t.get_value())), RIGHT, buff=0.1))
        lb = always_redraw(lambda: T("[B]", 26, C2).next_to(ax.c2p(t.get_value(), cB(t.get_value())), RIGHT, buff=0.1))

        nl = NumberLine(x_range=[0, 3, 0.5], length=5.0, color=GREY_B, include_tip=False).move_to([3.6, -0.6, 0])
        nn = VGroup(*[T(f"{v:g}", 20, GREY_A).next_to(nl.n2p(v), DOWN, buff=0.12) for v in (0, 1, 2, 3)])
        kmark = VGroup(Line(nl.n2p(2) + DOWN * 0.3, nl.n2p(2) + UP * 0.3, color=HI, stroke_width=5),
                       T("K", 30, HI).next_to(nl.n2p(2), UP, buff=0.35))
        def qval():
            tv = t.get_value()
            return cB(tv) / cA(tv) if tv >= 4 else 2.0
        qm = always_redraw(lambda: VGroup(Triangle(color=C3, fill_opacity=1).scale(0.16).rotate(PI)
                                          .move_to(nl.n2p(qval()) + DOWN * 0.0 + DOWN * 0.62),
                                          T(f"Q = {qval():.2f}", 28, C3).move_to(nl.n2p(qval()) + DOWN * 1.15)))
        self.play(Create(nl), FadeIn(nn), FadeIn(kmark), run_time=0.7)
        self.add(ca, cb, la, lb, qm)
        self.play(t.animate.set_value(3.99), run_time=1.6, rate_func=linear)
        self.caption("At equilibrium Q = K = 2.0.", wait=0.6)
        self.play(t.animate.set_value(4.02), run_time=0.5)
        self.caption("Add A: [A] jumps to 1.6 M, so Q = 1.25 < K.", wait=1.0)
        fwd = T("Q < K  →  shifts forward", MID, C3).move_to([3.6, 1.4, 0])
        self.play(FadeIn(fwd, shift=RIGHT * 0.3))
        self.caption("The forward reaction runs faster to use up A.", wait=0.2)
        self.play(t.animate.set_value(10), run_time=3.0, rate_func=linear)
        self.caption("New equilibrium: 1.2 M A, 2.4 M B, Q = K again.", wait=1.4)
        self.ending("Is Q bigger or smaller than K in your problem?")
