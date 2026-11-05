import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csp-debugging-logic-error",
    "title": "Finding a logic error with test cases and tracing",
    "courses": ["AP Computer Science Principles"],
    "unit": "CSP 1: Creative Development",
    "ced_topics": ["1.4"],
    "concept": "A logic error makes a program run but give wrong output; testing with varied inputs (including edge cases) exposes it, and tracing the variables shows where it comes from",
    "description": "An AP pseudocode program finds the largest number with max ← 0 and FOR EACH: test 1 with [3, 8, 5] traces max 0 → 3 → 8 and correctly displays 8; test 2 with all negatives [-4, -2, -9] never changes max, so it displays 0 instead of -2; the first line is fixed to max ← nums[1] and the retest displays -2.",
    "tags": ["logic error", "debugging", "test cases", "edge case", "tracing variables", "syntax error vs logic error", "run-time error", "find maximum", "hand tracing"],
    "aliases": ["what is a logic error", "how do I find a bug that doesn't crash", "why does my program give the wrong answer"],
    "example": "max program with max ← 0 tested on [3, 8, 5] and [-4, -2, -9]",
}


def jcode(lines, size=30):
    """code() with leading spaces kept as indentation."""
    g = code(lines, size=size)
    txt = g[1]
    one = Text("x", font="monospace", font_size=size).width
    adv = (Text("x" * 11, font="monospace", font_size=size).width - one) / 10
    for i, s in enumerate(lines):
        n = len(s) - len(s.lstrip(" "))
        if n:
            txt[i].shift(RIGHT * adv * n)
    bg = SurroundingRectangle(txt, buff=0.25, color=GREY_D, stroke_width=2, fill_color=BLACK, fill_opacity=0.25,
                              corner_radius=0.1)
    return VGroup(bg, txt)


class CspDebuggingLogicError(BoardScene):
    def goto(self, i, run_time=0.25):
        y = self.txt[i].get_center()[1]
        x = self.txt.get_center()[0]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.5, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([x, y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([x, y, 0]), run_time=run_time)

    def construct(self):
        self.title("Finding a logic error")
        lines = ["max ← 0", "FOR EACH n IN nums", "{", "   IF (n > max)", "   {", "      max ← n", "   }", "}",
                 "DISPLAY(max)"]
        panel = jcode(lines, size=28).move_to([-4.0, 0.1, 0])
        self.txt = panel[1]
        self.bar = None
        self.play(FadeIn(panel), run_time=0.6)

        mbox = Rectangle(width=1.4, height=0.8, stroke_color=C1, stroke_width=3).move_to([1.6, 0.4, 0])
        mlab = T("max", MID, C1).next_to(mbox, LEFT, buff=0.2)
        mval = T("", MID)
        self.add(mbox, mlab)
        out = T("", MID)

        def run(vals, expected, init, fast):
            nonlocal mval, out
            rt = 0.18 if fast else 0.28
            lst = T("nums = [" + ", ".join(str(v) for v in vals) + "]", MID, C2).move_to([3.3, 2.0, 0])
            self.play(FadeIn(lst), FadeOut(out), run_time=0.4)
            self.goto(0, rt)
            m = init if init is not None else 0
            newm = T(str(m), MID, HI).move_to(mbox)
            self.play(FadeOut(mval), FadeIn(newm), run_time=rt)
            mval = newm
            for v in vals:
                self.goto(1, rt)
                self.goto(3, rt)
                if v > m:
                    m = v
                    self.goto(5, rt)
                    newm = T(str(m), MID, HI).move_to(mbox)
                    self.play(FadeOut(mval), FadeIn(newm), run_time=rt)
                    mval = newm
            self.goto(8, rt)
            ok = m == expected
            out = T(f"displays {m}   (expected {expected})", MID, C2 if ok else C3).move_to([3.3, -0.9, 0])
            self.play(FadeIn(out, shift=UP * 0.2), run_time=0.4)
            return lst

        l1 = run([3, 8, 5], 8, None, False)
        self.caption("Test 1: [3, 8, 5] displays 8, as expected.", wait=0.6)
        self.play(FadeOut(l1), run_time=0.3)
        l2 = run([-4, -2, -9], -2, None, True)
        self.caption("Test 2, all negatives: it displays 0, not -2.", wait=0.8)
        self.play(Indicate(self.txt[0], color=C3), run_time=0.7)
        self.caption("It runs, but the output is wrong: a logic error.", wait=0.6)
        self.caption("Trace it: max starts at 0 and no n beats 0.", wait=0.8)
        fix = Text("max ← nums[1]", font="monospace", font_size=28, color=C2).move_to(self.txt[0], aligned_edge=LEFT)
        newbg = SurroundingRectangle(VGroup(fix, *self.txt[1:]), buff=0.25, color=GREY_D, stroke_width=2,
                                     fill_color=BLACK, fill_opacity=0.25, corner_radius=0.1)
        self.play(Transform(self.txt[0], fix), Transform(panel[0], newbg), FadeOut(l2), run_time=0.7)
        self.caption("Fix: start max at nums[1], then test again.", wait=0.2)
        run([-4, -2, -9], -2, -4, True)
        self.play(FadeOut(self.bar), run_time=0.3)
        self.caption("Now both tests pass. Test edge cases too!", wait=1.2)
        self.ending("Which input would show the bug in your program?")
