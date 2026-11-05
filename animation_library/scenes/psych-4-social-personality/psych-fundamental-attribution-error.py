import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "psych-fundamental-attribution-error",
    "title": "The fundamental attribution error and actor-observer bias",
    "courses": ["AP Psychology"],
    "unit": "Psych 4: Social Psychology and Personality",
    "ced_topics": ["4.1"],
    "concept": "When explaining other people's behavior we overestimate dispositional (personal) causes and underestimate situational causes (fundamental attribution error); for our own behavior we lean toward situational causes (actor-observer bias)",
    "description": "A classmate walks in late. A balance scale weighs a dispositional explanation ('lazy, careless') against situational ones ('bus broke down', 'traffic'); the observer piles weight on the dispositional side and the beam tips toward the person. Then the same lateness happens to you, and the beam tips the other way toward the situation (actor-observer bias).",
    "tags": ["fundamental attribution error", "attribution theory", "dispositional attribution", "situational attribution", "actor-observer bias", "person perception", "explanatory style", "internal vs external attribution", "self-serving bias", "social psychology"],
    "aliases": ["what is the fundamental attribution error", "dispositional vs situational attribution", "actor observer bias example"],
    "example": "a classmate arrives late: 'lazy' (dispositional) vs 'the bus broke down' (situational)",
}


class PsychFundamentalAttributionError(BoardScene):
    def construct(self):
        self.title("Why did they arrive late?")
        pivot = np.array([0, -0.9, 0])
        stand = Polygon(pivot, pivot + DL * 0.9 + LEFT * 0.2, pivot + DR * 0.9 + RIGHT * 0.2, color=GREY_A,
                        stroke_width=3).set_fill(GREY_D, 0.6)
        beam = Line(LEFT * 3.6, RIGHT * 3.6, color=CHALK, stroke_width=6).move_to(pivot)

        def pan(color, label):
            p = VGroup(Line(LEFT * 1.3, RIGHT * 1.3, color=color, stroke_width=5),
                       T(label, SMALL, color))
            p[1].next_to(p[0], DOWN, buff=0.22)
            return p
        lp, rp = pan(C3, "the person"), pan(C1, "the situation")
        lp[1].shift(LEFT * 0.45)
        rp[1].shift(RIGHT * 0.45)
        scale = VGroup(beam, lp, rp)

        def place(angle):
            b = Line(LEFT * 3.6, RIGHT * 3.6).rotate(angle).move_to(pivot)
            return b.get_start(), b.get_end()

        def arrange(angle):
            a, b = place(angle)
            beam.put_start_and_end_on(a, b)
            lp.shift(a - lp[0].get_center())
            rp.shift(b - rp[0].get_center())
        arrange(0)
        self.play(FadeIn(stand), Create(beam), FadeIn(lp), FadeIn(rp), run_time=1)
        self.caption("A classmate walks in late. Why?", wait=0.6)
        d_w = [box("lazy", C3, size=SMALL), box("careless", C3, size=SMALL)]
        s_w = [box("bus broke down", C1, size=22)]
        d_w[0].next_to(lp[0], UP, buff=0.05)
        d_w[1].next_to(d_w[0], UP, buff=0.05)
        s_w[0].next_to(rp[0], UP, buff=0.05)
        self.play(FadeIn(d_w[0], shift=DOWN), FadeIn(d_w[1], shift=DOWN), FadeIn(s_w[0], shift=DOWN), run_time=0.8)
        weights = VGroup(*d_w, *s_w)

        def tilt(angle, run_time=1.2):
            a, b = place(angle)
            sh_l = a - lp[0].get_center()
            sh_r = b - rp[0].get_center()
            return [beam.animate.put_start_and_end_on(a, b), lp.animate.shift(sh_l), rp.animate.shift(sh_r),
                    *[w.animate.shift(sh_l) for w in d_w], *[w.animate.shift(sh_r) for w in s_w]]
        self.play(*tilt(0.22), run_time=1.2)
        self.caption("Observers blame the person's traits (dispositional)...", color=C3, wait=0.9)
        self.caption("...and underweight the situation.", color=C1, wait=0.9)
        tag = T("fundamental attribution error", MID, HI).move_to([0, 2.5, 0])
        self.play(Write(tag))
        self.wait(0.8)

        you = T("Now YOU are the one who is late.", SMALL, CHALK).move_to([0, 1.95, 0])
        self.play(FadeIn(you))
        extra = box("traffic", C1, size=22).next_to(s_w[0], UP, buff=0.05)
        self.play(FadeIn(extra, shift=DOWN), FadeOut(d_w[1]), run_time=0.8)
        s_w.append(extra)
        d_w = [d_w[0]]
        self.play(*tilt(-0.22), run_time=1.2)
        tag2 = T("actor-observer bias", MID, HI).move_to(tag)
        self.play(ReplacementTransform(tag, tag2))
        self.caption("For yourself, you point to the situation.", color=C1, wait=1.4)
        self.ending("Does your example blame the person or the situation?")
