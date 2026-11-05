import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csp-lossless-lossy-compression",
    "title": "Lossless vs lossy compression",
    "courses": ["AP Computer Science Principles"],
    "unit": "CSP 2: Data",
    "ced_topics": ["2.2"],
    "concept": "Lossless compression shrinks data so that the original can be rebuilt exactly; lossy compression throws away some information to shrink it more, so only an approximation can be rebuilt",
    "description": "A row of 14 coloured symbols AAAAABBBCCCCCC is run-length encoded as 5A 3B 6C, 14 symbols down to 6, and decompressed back to an identical row; then a row of 8 grey pixel shades is shrunk by averaging neighbouring pairs into 4 shades, and expanding them back gives pairs of equal shades that do not match the originals.",
    "tags": ["data compression", "lossless compression", "lossy compression", "run-length encoding", "reduce file size", "rebuild original exactly", "images audio video compression", "tradeoff quality size", "bits saved"],
    "aliases": ["what is the difference between lossless and lossy", "when should I use lossy compression", "how does run length encoding work"],
    "example": "AAAAABBBCCCCCC → 5A3B6C; 8 pixel shades averaged in pairs to 4",
}


def sym(ch, color, s=0.62):
    sq = Square(s, stroke_color=color, stroke_width=2, fill_color=color, fill_opacity=0.5)
    return VGroup(sq, T(ch, 24).move_to(sq))


class CspLosslessLossyCompression(BoardScene):
    def construct(self):
        self.title("Lossless vs lossy compression")
        cols = {"A": C1, "B": C3, "C": C2}
        data = "AAAAABBBCCCCCC"
        row = VGroup(*[sym(ch, cols[ch]) for ch in data]).arrange(RIGHT, buff=0.06).move_to([0, 2.15, 0])
        tag1 = T("14 symbols", SMALL, GREY_A).next_to(row, DOWN, buff=0.15).align_to(row, LEFT)
        self.play(LaggedStart(*[FadeIn(s) for s in row], lag_ratio=0.04), FadeIn(tag1), run_time=0.9)
        enc = VGroup(*[VGroup(T(n, MID, cols[ch]), sym(ch, cols[ch])).arrange(RIGHT, buff=0.08)
                       for n, ch in (("5", "A"), ("3", "B"), ("6", "C"))]).arrange(RIGHT, buff=0.35)
        enc.move_to([-3.2, 0.7, 0])
        groups = [row[0:5], row[5:8], row[8:14]]
        self.play(*[TransformFromCopy(g, e) for g, e in zip(groups, enc)], run_time=1.1)
        t2 = T("6 symbols", SMALL, GREY_A).next_to(enc, DOWN, buff=0.12)
        self.play(FadeIn(t2), run_time=0.3)
        self.caption("Lossless: store each run once, like 5A 3B 6C.", wait=0.6)
        back = row.copy().scale(0.55).move_to([3.0, 0.7, 0])
        ar = Arrow(enc.get_right(), back.get_left(), buff=0.25, color=GREY_A, stroke_width=4)
        same = T("exact copy ✓", SMALL, C2).next_to(back, DOWN, buff=0.12)
        self.play(GrowArrow(ar), TransformFromCopy(enc, back), run_time=0.9)
        self.play(FadeIn(same), run_time=0.3)
        self.caption("Decompressing rebuilds the original exactly.", wait=0.8)

        sep = Line([-6.3, -0.3, 0], [6.3, -0.3, 0], color=GREY_D, stroke_width=2)
        shades = [0.15, 0.35, 0.55, 0.6, 0.9, 0.7, 0.3, 0.5]

        def px(v, s=0.55):
            return Square(s, stroke_color=GREY_B, stroke_width=2, fill_color=interpolate_color(BLACK, WHITE, v),
                          fill_opacity=1)
        orig = VGroup(*[px(v) for v in shades]).arrange(RIGHT, buff=0.05).move_to([-4.3, -1.3, 0])
        ol = T("8 pixels", SMALL, GREY_A).next_to(orig, DOWN, buff=0.12)
        self.play(Create(sep), FadeIn(orig), FadeIn(ol), run_time=0.7)
        avg = [(shades[2 * i] + shades[2 * i + 1]) / 2 for i in range(4)]
        small = VGroup(*[px(v) for v in avg]).arrange(RIGHT, buff=0.05).move_to([0.0, -1.3, 0])
        sl = T("4 averages", SMALL, GREY_A).next_to(small, DOWN, buff=0.12)
        a2 = Arrow(orig.get_right(), small.get_left(), buff=0.2, color=GREY_A, stroke_width=4)
        self.play(GrowArrow(a2), *[TransformFromCopy(VGroup(orig[2 * i], orig[2 * i + 1]), small[i]) for i in range(4)],
                  FadeIn(sl), run_time=1.0)
        self.caption("Lossy: average neighbours and keep fewer values.", wait=0.6)
        rebuilt = VGroup(*[px(avg[i // 2], 0.42) for i in range(8)]).arrange(RIGHT, buff=0.03).move_to([4.6, -1.3, 0])
        a3 = Arrow(small.get_right(), rebuilt.get_left(), buff=0.2, color=GREY_A, stroke_width=4)
        bad = T("not the original ✗", SMALL, C3).next_to(rebuilt, DOWN, buff=0.12)
        self.play(GrowArrow(a3), FadeIn(rebuilt), run_time=0.8)
        self.play(FadeIn(bad), run_time=0.3)
        self.caption("Smaller files, but the lost detail can't come back.", wait=1.2)
        self.caption("Exact rebuild needed? Lossless. Smallest size? Lossy.", wait=1.5)
        self.ending("Does your situation need the original back exactly?")
