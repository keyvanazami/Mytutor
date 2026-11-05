import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-dna-antiparallel",
    "title": "DNA structure: antiparallel strands and base pairing",
    "courses": ["AP Biology"],
    "unit": "Bio 1: Chemistry of Life",
    "ced_topics": ["1.6"],
    "concept": "Each DNA strand is a sugar-phosphate backbone with a 5′ and a 3′ end; the two strands run antiparallel and are held together by hydrogen bonds between complementary bases, A with T (2 hydrogen bonds) and G with C (3), a purine always opposite a pyrimidine",
    "description": "The left strand is built from four nucleotides (phosphate, sugar, base) joined 5′ to 3′ down the page; the right backbone appears running the other way, 3′ at the top. Complementary bases slide in: A–T with two dashed hydrogen bonds, G–C with three. Arrows show the two strands pointing in opposite directions, and the pair widths are all equal because each pair is one purine plus one pyrimidine.",
    "tags": ["DNA structure", "antiparallel strands", "5 prime and 3 prime ends", "complementary base pairing", "A pairs with T", "G pairs with C", "hydrogen bonds between bases", "purines and pyrimidines", "sugar-phosphate backbone", "nucleotides"],
    "aliases": ["what does antiparallel mean", "why does G-C have three hydrogen bonds", "how to write the complementary strand"],
    "example": "5′-ATGC-3′ paired with 3′-TACG-5′",
}

PUR = {"A", "G"}
COL = {"A": C2, "T": C3, "G": C1, "C": C4}


class BioDnaAntiparallel(BoardScene):
    def construct(self):
        self.title("DNA: antiparallel strands")
        left_seq, right_seq = "ATGC", "TACG"
        ys = [1.9, 0.75, -0.4, -1.55]
        xl, xr = -2.6, 2.6
        bb_l = VGroup(*[Line([xl, ys[i], 0], [xl, ys[i + 1], 0], color=GREY_A, stroke_width=5) for i in range(3)])
        sug_l = VGroup(*[Square(0.42, color=GREY_B, stroke_width=3).set_fill(GREY_B, 0.3).move_to([xl, y, 0]) for y in ys])
        ph_l = VGroup(*[Circle(0.16, color=HI, stroke_width=3).set_fill(HI, 0.6).move_to([xl, y + 0.57, 0]) for y in ys])
        self.play(LaggedStart(*[AnimationGroup(FadeIn(p), FadeIn(s)) for p, s in zip(ph_l, sug_l)], lag_ratio=0.25),
                  Create(bb_l), run_time=1.6)
        key = VGroup(T("● phosphate", 22, HI), T("■ sugar", 22, GREY_B)).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        key.move_to([-5.4, 1.9, 0])
        t5 = T("5′", MID, HI).next_to(ph_l[0], UP, buff=0.1)
        t3 = T("3′", MID, HI).next_to(sug_l[-1], DOWN, buff=0.12)
        self.play(FadeIn(key), Write(t5), Write(t3))
        down = Arrow([xl - 0.9, 2.0, 0], [xl - 0.9, -1.7, 0], buff=0, color=C1, stroke_width=6)
        self.play(GrowArrow(down))
        self.caption("One strand: nucleotides linked 5′ → 3′.", wait=1.0)

        bb_r = VGroup(*[Line([xr, ys[i], 0], [xr, ys[i + 1], 0], color=GREY_A, stroke_width=5) for i in range(3)])
        sug_r = VGroup(*[Square(0.42, color=GREY_B, stroke_width=3).set_fill(GREY_B, 0.3).move_to([xr, y, 0]) for y in ys])
        ph_r = VGroup(*[Circle(0.16, color=HI, stroke_width=3).set_fill(HI, 0.6).move_to([xr, y - 0.57, 0]) for y in ys])
        r3 = T("3′", MID, HI).next_to(sug_r[0], UP, buff=0.12)
        r5 = T("5′", MID, HI).next_to(ph_r[-1], DOWN, buff=0.1)
        up = Arrow([xr + 0.9, -1.7, 0], [xr + 0.9, 2.0, 0], buff=0, color=C2, stroke_width=6)
        self.play(Create(bb_r), FadeIn(sug_r), FadeIn(ph_r), Write(r3), Write(r5), GrowArrow(up), run_time=1.4)
        self.caption("The partner strand runs the other way: antiparallel.", wait=1.2)

        bases, hbs = VGroup(), VGroup()
        for i, (bl, br) in enumerate(zip(left_seq, right_seq)):
            y = ys[i]
            wl = 1.95 if bl in PUR else 1.35
            wr = 3.3 - wl
            L = box(bl, COL[bl], MID, width=wl, height=0.55, fill=0.35)
            R = box(br, COL[br], MID, width=wr, height=0.55, fill=0.35)
            L.move_to([xl + 0.25 + wl / 2, y, 0])
            R.move_to([xr - 0.25 - wr / 2, y, 0])
            gap_l, gap_r = L.get_right()[0], R.get_left()[0]
            n = 2 if bl in "AT" else 3
            hb = VGroup(*[DashedLine([gap_l, y + dy, 0], [gap_r + 0.0, y + dy, 0], color=HI, stroke_width=3,
                                     dash_length=0.05) for dy in np.linspace(-0.16, 0.16, n)])
            bases.add(VGroup(L, R))
            hbs.add(hb)
        for i in range(4):
            L, R = bases[i]
            self.play(FadeIn(L, shift=RIGHT * 0.4), FadeIn(R, shift=LEFT * 0.4), run_time=0.5)
            self.play(LaggedStart(*[Create(h) for h in hbs[i]], lag_ratio=0.3), run_time=0.5)
        self.caption("A–T: 2 hydrogen bonds. G–C: 3 hydrogen bonds.", wait=1.4)
        note = VGroup(T("purine + pyrimidine", SMALL, C2), T("= same width", SMALL, C2)).arrange(DOWN, buff=0.08)
        note.move_to([5.3, 0.2, 0])
        self.play(Write(note), *[Indicate(b, color=C2, scale_factor=1.05) for b in bases])
        self.caption("Every rung is one purine and one pyrimidine.", wait=1.4)
        self.ending("Which end is 5′ in your strand?")
