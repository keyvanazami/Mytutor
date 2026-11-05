import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-chi-square-genetics",
    "title": "Chi-square test for a genetics cross",
    "courses": ["AP Biology"],
    "unit": "Bio 5: Heredity",
    "ced_topics": ["5.3"],
    "concept": "To test whether cross results fit a Mendelian ratio, compute expected counts from the ratio, add (observed − expected)² / expected over the classes, and compare χ² with the critical value for df = classes − 1 at p = 0.05; if χ² is smaller, the deviation is small enough to be chance (fail to reject the null hypothesis)",
    "description": "An F2 cross of 400 plants gives 290 purple and 110 white; the expected 3:1 counts are 300 and 100, drawn as dashed lines over the observed bars. The two terms (290 − 300)²/300 = 0.33 and (110 − 100)²/100 = 1.00 add to χ² = 1.33. On a number line the critical value 3.84 (df = 1, p = 0.05) marks the start of the rejection region; 1.33 lands well below it, so the data fit a 3:1 ratio.",
    "tags": ["chi-square test", "chi square genetics", "observed vs expected", "critical value 3.84", "degrees of freedom", "null hypothesis", "3:1 ratio", "p = 0.05", "goodness of fit", "fail to reject"],
    "aliases": ["how to do a chi square in AP Bio", "what does it mean if chi square is less than the critical value", "how to find degrees of freedom for chi square"],
    "example": "400 F2 plants: 290 purple, 110 white vs expected 300 : 100 → χ² = 1.33 < 3.84",
}


class BioChiSquareGenetics(BoardScene):
    def construct(self):
        self.title("Chi-square for a genetics cross")
        ax, ex = board_axes((0, 3, 1), (0, 350, 100), x_len=4.6, y_len=3.4, numbers=True, x_label="", y_label="count",
                            size=20)
        for m in [m for m in ex if m.text in ("1", "2", "3")]:
            ex.remove(m)
        VGroup(ax, ex).move_to([-3.7, 0.6, 0])
        obs, exp = [290, 110], [300, 100]
        names = ["purple", "white"]
        cols = [C4, GREY_A]
        bars = VGroup(*[hist_bars(ax, [k + 0.6], [o], 0.8, color=cols[k], opacity=0.6)[0] for k, o in enumerate(obs)])
        nl = VGroup(*[VGroup(T(n, 24, cols[k]), T(str(o), 24, cols[k])).arrange(DOWN, buff=0.05).next_to(ax.c2p(k + 1, 0), DOWN, buff=0.15) for k, (n, o) in enumerate(zip(names, obs))])
        self.play(Create(ax), FadeIn(ex), run_time=0.8)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.2), Write(nl), run_time=1.2)
        self.caption("400 offspring of Pp × Pp: 290 purple, 110 white.", wait=0.8)
        el = VGroup(*[DashedLine(ax.c2p(k + 0.5, e), ax.c2p(k + 1.5, e), color=HI, stroke_width=4) for k, e in enumerate(exp)])
        elab = T("expected 3 : 1 → 300 : 100", SMALL, HI).move_to([-3.4, 2.65, 0])
        self.play(Create(el), Write(elab))
        self.caption("Null hypothesis: the 3:1 ratio holds.", wait=0.8)

        terms = side_panel(T("(290 − 300)² / 300 = 0.33", SMALL), T("(110 − 100)² / 100 = 1.00", SMALL),
                           T("χ² = 1.33", BIG, HI), center_x=3.6, width=5.4, top=2.4, buff=0.25)
        self.play(Write(terms[0]), Indicate(bars[0], color=HI))
        self.play(Write(terms[1]), Indicate(bars[1], color=HI))
        self.play(Write(terms[2]))
        self.caption("Add (observed − expected)² / expected.", wait=0.8)

        nline, nums = number_line(0, 6, 1, length=5.6, size=20)
        VGroup(nline, nums).move_to([3.6, -1.35, 0])
        crit = nline.n2p(3.84)
        rej = Rectangle(width=nline.n2p(6)[0] - crit[0], height=0.35, stroke_width=0).set_fill(C3, 0.5)
        rej.move_to([(crit[0] + nline.n2p(6)[0]) / 2, crit[1] + 0.2, 0])
        cl = T("3.84", 24, C3).next_to(rej, UP, buff=0.1).align_to(rej, LEFT)
        df = T("df = 2 − 1 = 1,  p = 0.05", 24, GREY_A).next_to(nline, UP, buff=0.75)
        self.play(Create(nline), FadeIn(nums), Write(df))
        self.play(FadeIn(rej), Write(cl))
        dot = Dot(nline.n2p(0), radius=0.13, color=HI)
        self.play(FadeIn(dot))
        self.play(dot.animate.move_to(nline.n2p(1.33)), run_time=1.0)
        self.caption("Critical value for df = 1 is 3.84.", wait=0.8)
        self.caption("1.33 < 3.84: fail to reject; the data fit 3:1.", color=HI, wait=1.4)
        self.ending("What is df and the critical value in your problem?")
