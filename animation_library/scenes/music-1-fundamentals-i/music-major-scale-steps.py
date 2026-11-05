import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "music-major-scale-steps",
    "title": "The major scale: whole and half steps on a keyboard",
    "courses": ["AP Music Theory"],
    "unit": "Music 1: Music Fundamentals I: Pitch, Major Scales and Key Signatures, Rhythm, Meter, and Expressive Elements",
    "ced_topics": ["1.3", "1.4"],
    "concept": "A half step is the distance between two adjacent keys on the keyboard and a whole step is two half steps; every major scale follows the pattern W W H W W W H, so starting it on a new tonic forces sharps or flats where the pattern needs them",
    "description": "A two-octave keyboard is drawn. Starting on C, the eight keys of C major light up one by one with arcs labelled W, W, H, W, W, W, H: the half steps fall between E-F and B-C, where no black key sits between. The same pattern is then started on G: G, A, B, C, D, E, and the seventh note must be F♯ (a black key) to keep a whole step from E and a half step to G, which is why G major has one sharp.",
    "tags": ["major scale", "whole step", "half step", "W W H W W W H", "keyboard", "scale degrees", "G major F sharp", "semitone", "tonic", "building a major scale"],
    "aliases": ["what is the pattern of a major scale", "why does G major have an F sharp", "what is a half step vs a whole step"],
    "example": "C major (no sharps or flats) and G major (F♯)",
}

WHITE_KEY = "#ece8dc"
LETTERS = ["C", "D", "E", "F", "G", "A", "B"]
# chromatic index within an octave -> (white index or None, black-key left white index)
CHROM = [(0, None), (None, 0), (1, None), (None, 1), (2, None), (3, None), (None, 3), (4, None), (None, 4),
         (5, None), (None, 5), (6, None)]
NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]


class MusicMajorScaleSteps(BoardScene):
    def construct(self):
        self.title("Building a major scale")
        w, hw, hb = 0.82, 2.5, 1.55
        x0, ytop = -14 * w / 2, 0.75
        whites, blacks = VGroup(), VGroup()
        for i in range(14):
            r = Rectangle(width=w, height=hw, stroke_color=GREY_D, stroke_width=2, fill_color=WHITE_KEY, fill_opacity=1)
            r.move_to([x0 + (i + 0.5) * w, ytop - hw / 2, 0])
            whites.add(r)
        black_pos = {}
        for octave in range(2):
            for wi in (0, 1, 3, 4, 5):
                i = octave * 7 + wi
                b = Rectangle(width=w * 0.58, height=hb, stroke_width=0, fill_color=BLACK, fill_opacity=1)
                b.move_to([x0 + (i + 1) * w, ytop - hb / 2, 0])
                blacks.add(b)
                black_pos[(octave, wi)] = b
        names = VGroup(*[T(LETTERS[i % 7], 24, BLACK).move_to(whites[i].get_bottom() + UP * 0.3) for i in range(14)])
        self.play(FadeIn(whites), FadeIn(blacks), FadeIn(names), run_time=1)

        def key(n):
            octave, k = divmod(n, 12)
            wi, bl = CHROM[k]
            return whites[octave * 7 + wi] if wi is not None else black_pos[(octave, bl)]

        def build(root, color):
            steps = [2, 2, 1, 2, 2, 2, 1]
            ns = [root]
            for s in steps:
                ns.append(ns[-1] + s)
            marks, arcs = VGroup(), VGroup()
            for n in ns:
                k = key(n)
                is_black = k.height < hw - 0.1
                p = k.get_bottom() + UP * (0.35 if is_black else 0.75)
                marks.add(Dot(p, radius=0.16, color=color))
            for i, s in enumerate(steps):
                a, b = key(ns[i]).get_top() + UP * 0.15, key(ns[i + 1]).get_top() + UP * 0.15
                arc = ArcBetweenPoints(a, b, angle=-PI / 2, color=HI if s == 1 else color, stroke_width=4)
                lab = T("H" if s == 1 else "W", SMALL, HI if s == 1 else color).next_to(arc, UP, buff=0.05)
                arcs.add(VGroup(arc, lab))
            return ns, marks, arcs
        pat = T("W  W  H  W  W  W  H", MID, CHALK).move_to([0, 2.55, 0])
        ns, marks, arcs = build(0, C1)
        self.play(FadeIn(marks[0]))
        self.caption("Half step: the very next key. Whole step: two.", wait=0.6)
        for i in range(7):
            self.play(Create(arcs[i]), FadeIn(marks[i + 1]), run_time=0.5)
        self.play(FadeIn(pat))
        self.caption("C major: W W H W W W H, all white keys.", color=C1, wait=0.8)
        hs = VGroup(arcs[2], arcs[6])
        self.play(Indicate(hs, color=HI))
        self.caption("Half steps E-F and B-C have no black key between.", color=HI, wait=1.0)
        self.play(FadeOut(marks), FadeOut(arcs), run_time=0.5)

        ns, marks, arcs = build(7, C2)
        self.play(FadeIn(marks[0]))
        for i in range(7):
            self.play(Create(arcs[i]), FadeIn(marks[i + 1]), run_time=0.45)
        fs = T("F♯", MID, C3).next_to([marks[6].get_center()[0], whites.get_bottom()[1], 0], DOWN, buff=0.15)
        self.play(Indicate(marks[6], color=C3, scale_factor=1.8), FadeIn(fs))
        self.caption("Same pattern from G needs F♯, not F.", color=C3, wait=1.0)
        self.caption("So G major has one sharp: F♯.", color=C2, wait=1.2)
        self.ending("Where does the pattern need a black key in your scale?")

