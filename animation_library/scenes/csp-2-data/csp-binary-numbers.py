import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csp-binary-numbers",
    "title": "Binary numbers: bits and place values",
    "courses": ["AP Computer Science Principles"],
    "unit": "CSP 2: Data",
    "ced_topics": ["2.1"],
    "concept": "In binary (base 2) each bit's place value is a power of 2, a number's value is the sum of the place values whose bit is 1, and n bits can represent 2ⁿ different values",
    "description": "Eight bit cells sit under place values 128, 64, 32, 16, 8, 4, 2, 1; the bits of 00101101 light up and their place values 32, 8, 4 and 1 drop down and add to 45; then every bit flips to 1 to give the largest 8-bit value 255, so 8 bits give 2⁸ = 256 values from 0 to 255.",
    "tags": ["binary numbers", "bits", "place value powers of 2", "binary to decimal", "decimal to binary", "base 2", "byte 8 bits", "2 to the n values", "largest number with n bits"],
    "aliases": ["how do I convert binary to decimal", "what is 00101101 in decimal", "how many values can 8 bits represent"],
    "example": "00101101 = 32 + 8 + 4 + 1 = 45; 11111111 = 255",
}


class CspBinaryNumbers(BoardScene):
    def construct(self):
        self.title("Binary numbers")
        places = [128, 64, 32, 16, 8, 4, 2, 1]
        bits = "00101101"
        cells = VGroup(*[Square(1.15, stroke_color=C1, stroke_width=3, fill_color=C1, fill_opacity=0.1)
                         for _ in places]).arrange(RIGHT, buff=0.12).move_to([0, 0.9, 0])
        pv = VGroup(*[T(str(p), SMALL, GREY_A).next_to(c, UP, buff=0.2) for p, c in zip(places, cells)])
        pw = VGroup(*[T(f"2{'⁷⁶⁵⁴³²¹⁰'[k]}", 22, GREY_B).next_to(pv[k], UP, buff=0.1) for k in range(8)])
        self.play(Create(cells), FadeIn(pv), FadeIn(pw), run_time=1.0)
        self.caption("Each bit has a place value: a power of 2.", wait=0.8)
        digs = VGroup(*[Text(b, font="monospace", font_size=48, color=CHALK).move_to(c) for b, c in zip(bits, cells)])
        self.play(LaggedStart(*[FadeIn(d, scale=1.4) for d in digs], lag_ratio=0.1), run_time=1.0)
        ones = [k for k, b in enumerate(bits) if b == "1"]
        self.play(*[cells[k].animate.set_fill(HI, 0.35) for k in ones], *[digs[k].animate.set_color(HI) for k in ones],
                  *[pv[k].animate.set_color(HI) for k in ones], run_time=0.6)
        self.caption("Add the place values where the bit is 1.", wait=0.3)
        terms = VGroup(*[T(str(places[k]), MID, HI) for k in ones])
        plus = [T("+", MID) for _ in ones[:-1]]
        eq_parts = []
        for i, t in enumerate(terms):
            eq_parts.append(t)
            if i < len(plus):
                eq_parts.append(plus[i])
        total = T("= 45", MID, C2)
        line = VGroup(*eq_parts, total).arrange(RIGHT, buff=0.25).move_to([0, -1.1, 0])
        self.play(*[TransformFromCopy(pv[k], terms[i]) for i, k in enumerate(ones)], run_time=1.0)
        self.play(*[FadeIn(p) for p in plus], run_time=0.4)
        self.play(Write(total), run_time=0.6)
        self.caption("00101101 in binary is 45 in decimal.", wait=1.0)

        self.play(FadeOut(line), run_time=0.4)
        new = VGroup(*[Text("1", font="monospace", font_size=48, color=C2).move_to(c) for c in cells])
        self.play(LaggedStart(*[Transform(digs[k], new[k]) for k in range(8)], lag_ratio=0.1),
                  *[cells[k].animate.set_fill(C2, 0.3) for k in range(8)], *[pv[k].animate.set_color(C2) for k in range(8)],
                  run_time=1.2)
        big = T("11111111 = 128 + 64 + … + 1 = 255", MID, C2).move_to([0, -1.1, 0])
        self.play(Write(big), run_time=0.8)
        cnt = T("8 bits → 2⁸ = 256 values: 0 to 255", MID, HI).move_to([0, -2.0, 0])
        self.play(FadeIn(cnt, shift=UP * 0.2), run_time=0.6)
        self.caption("n bits can represent 2ⁿ different values.", wait=1.5)
        self.ending("Which place values are switched on in your number?")
