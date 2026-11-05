import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-recursion-factorial",
    "title": "Recursion and the call stack: factorial",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 4: Data Collections",
    "ced_topics": ["4.16"],
    "concept": "A recursive method calls itself on a smaller input; each call gets its own frame with its own parameter on the call stack, the base case stops the calls, and the waiting calls finish in reverse order as values return",
    "description": "fact(4) runs with a highlight in the code: frames fact(4), fact(3), fact(2) pile up on a call stack, each waiting on n * fact(n − 1); fact(1) hits the base case and returns 1; then the frames pop from the top as 2 × 1 = 2, 3 × 2 = 6 and 4 × 6 = 24 return down the stack.",
    "tags": ["recursion", "recursive method", "base case", "call stack", "factorial", "tracing recursion", "stack frames", "recursive call returns", "infinite recursion stack overflow"],
    "aliases": ["how do I trace a recursive method", "what is a base case", "what does fact(4) return"],
    "example": "fact(4) = 4 × 3 × 2 × 1 = 24 with base case n == 1",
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


class CsaRecursionFactorial(BoardScene):
    def goto(self, i, run_time=0.35):
        y = self.txt[i].get_center()[1]
        x = self.txt.get_center()[0]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.5, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([x, y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([x, y, 0]), run_time=run_time)

    def construct(self):
        self.title("Recursion: the call stack")
        lines = ["public static int fact(int n)", "{", "    if (n == 1)", "        return 1;",
                 "    return n * fact(n - 1);", "}"]
        panel = jcode(lines, size=26).move_to([-3.4, 0.6, 0])
        self.txt = panel[1]
        self.bar = None
        self.play(FadeIn(panel), run_time=0.6)
        floor = Line([1.2, -2.35, 0], [6.4, -2.35, 0], color=GREY_B, stroke_width=3)
        flab = T("call stack", SMALL, GREY_A).next_to(floor, DOWN, buff=0.1)
        self.play(Create(floor), FadeIn(flab), run_time=0.5)

        frames = []
        for k, n in enumerate([4, 3, 2, 1]):
            r = RoundedRectangle(width=4.8, height=0.8, corner_radius=0.1, stroke_color=C1, stroke_width=3,
                                 fill_color=C1, fill_opacity=0.15).move_to([3.8, -1.85 + 0.95 * k, 0])
            txt = T(f"fact({n}): {n} * fact({n - 1})" if n > 1 else "fact(1): base case", SMALL).move_to(r)
            fr = VGroup(r, txt)
            rt = 0.3 if k else 0.45
            self.goto(0, rt)
            self.play(FadeIn(fr, shift=DOWN * 0.3), run_time=rt + 0.1)
            self.goto(2, rt)
            if n > 1:
                self.goto(4, rt)
                self.play(fr[0].animate.set_stroke(GREY_B), fr[1].animate.set_color(GREY_A), run_time=0.25)
            frames.append(fr)
            if k == 0:
                self.caption("fact(4) must wait for fact(3) to return.", wait=0.6)
            if k == 2:
                self.caption("Each call gets its own frame and its own n.", wait=0.4)
        self.goto(3)
        self.play(frames[3][0].animate.set_stroke(C2).set_fill(C2, 0.3), run_time=0.4)
        self.caption("n == 1 is the base case: it returns 1.", wait=0.6)

        results = {1: 1}
        ret = T("1", MID, HI).next_to(frames[3], RIGHT, buff=0.2)
        self.play(FadeIn(ret), run_time=0.3)
        for k in (2, 1, 0):
            n = 4 - k
            val = n * results[n - 1]
            results[n] = val
            new_txt = T(f"fact({n}): {n} * {results[n - 1]} = {val}", SMALL, HI).move_to(frames[k][0])
            self.play(FadeOut(frames[k + 1], shift=UP * 0.3), ret.animate.next_to(frames[k], RIGHT, buff=0.2),
                      run_time=0.5)
            self.play(Transform(frames[k][1], new_txt), frames[k][0].animate.set_stroke(C2), FadeOut(ret), run_time=0.5)
            ret = T(str(val), MID, HI).next_to(frames[k], RIGHT, buff=0.2)
            if k == 2:
                self.caption("Frames finish top down: 2 × 1, 3 × 2, 4 × 6.", wait=0.2)
        self.play(FadeOut(self.bar), Indicate(frames[0], color=HI), run_time=0.6)
        self.caption("fact(4) returns 24 to whoever called it.", wait=1.4)
        self.ending("What is the base case, and does each call move toward it?")
