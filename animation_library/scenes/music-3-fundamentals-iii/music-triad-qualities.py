import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "music-triad-qualities",
    "title": "Triad qualities: major, minor, diminished, augmented",
    "courses": ["AP Music Theory"],
    "unit": "Music 3: Music Fundamentals III: Triads and Seventh Chords",
    "ced_topics": ["3.1"],
    "concept": "A triad is three notes stacked in thirds (root, third, fifth); its quality depends on the size of the thirds: major = major third + minor third, minor = minor third + major third, diminished = two minor thirds, augmented = two major thirds",
    "description": "On a treble staff, a C triad is stacked one note at a time: C (root, on a ledger line), E (third, bottom line) and G (fifth, second line), with arcs labelled 4 and 3 half steps (major third + minor third = C major). The chord is copied three times: lowering E to E♭ gives 3 + 4 (C minor), lowering G to G♭ as well gives 3 + 3 (C diminished), and raising G to G♯ from the major chord gives 4 + 4 (C augmented). Each chord is labelled with its quality.",
    "tags": ["triads", "chord quality", "major triad", "minor triad", "diminished triad", "augmented triad", "stacked thirds", "major third minor third", "root third fifth", "half steps in a chord"],
    "aliases": ["how do I tell if a triad is major or minor", "what makes a triad diminished", "how many half steps are in a major third"],
    "example": "C–E–G (4+3), C–E♭–G (3+4), C–E♭–G♭ (3+3), C–E–G♯ (4+4)",
}


class MusicTriadQualities(BoardScene):
    def construct(self):
        self.title("Triads: stacking thirds")
        sp, yb = 0.44, 0.2          # staff line spacing, bottom line (E4)
        left, right = -6.2, 6.2
        staff = VGroup(*[Line([left, yb + i * sp, 0], [right, yb + i * sp, 0], color=GREY_A, stroke_width=2) for i in range(5)])
        clef = T("treble", 24, GREY_A).move_to([left + 0.6, yb + 4 * sp + 0.35, 0])
        self.play(Create(staff), FadeIn(clef), run_time=0.8)

        def y_of(step):  # 0 = E4 (bottom line), 1 = F4, ... -2 = C4
            return yb + step * sp / 2

        def note(x, step, acc=None, color=CHALK):
            head = Ellipse(width=0.5, height=0.34, color=color, stroke_width=5).rotate(0.25).move_to([x, y_of(step), 0])
            g = VGroup(head)
            if step <= -2:
                g.add(Line([x - 0.42, y_of(-2), 0], [x + 0.42, y_of(-2), 0], color=GREY_A, stroke_width=2))
            if acc:
                g.add(T(acc, 46, color).next_to(head, LEFT, buff=0.1))
            return g
        chords = [
            ("major", [None, None, None], (4, 3), C1, -4.3),
            ("minor", [None, "♭", None], (3, 4), C2, -1.45),
            ("diminished", [None, "♭", "♭"], (3, 3), C4, 1.45),
            ("augmented", [None, None, "♯"], (4, 4), C3, 4.3),
        ]
        steps = [-2, 0, 2]
        letters = ["C", "E", "G"]
        # build the first chord slowly
        name, accs, iv, col, x = chords[0]
        tags = ["root", "3rd", "5th"]
        first = VGroup()
        for k in range(3):
            n = note(x, steps[k], accs[k], col)
            t = T(f"{letters[k]} ({tags[k]})", 22, col).next_to([x + 0.35, y_of(steps[k]), 0], RIGHT, buff=0.12)
            self.play(FadeIn(n, scale=1.3), FadeIn(t), run_time=0.5)
            first.add(VGroup(n, t))
        self.caption("A triad: three notes stacked in thirds.", wait=0.8)

        def label(name, iv, col, x, accs):
            names = "C – E" + (accs[1] or "") + " – G" + (accs[2] or "")
            return VGroup(T(name, SMALL, col), T(names, 24, CHALK), T(f"{iv[0]} + {iv[1]} half steps", 22, GREY_A)).arrange(
                DOWN, buff=0.1).move_to([x, -1.55, 0])
        lab0 = label(name, iv, col, x, accs)
        self.play(*[FadeOut(f[1]) for f in first], FadeIn(lab0), run_time=0.7)
        self.caption("Major: major 3rd (4) + minor 3rd (3).", color=C1, wait=1.0)
        caps = {"minor": "Minor: lower the 3rd. Now 3 + 4.",
                "diminished": "Diminished: lower the 5th too. 3 + 3.",
                "augmented": "Augmented: raise the 5th of major. 4 + 4."}
        for name, accs, iv, col, x in chords[1:]:
            ch = VGroup(*[note(x, steps[k], accs[k], col) for k in range(3)])
            src = VGroup(*[f[0] for f in first]).copy()
            self.play(ReplacementTransform(src, ch), run_time=0.8)
            lab = label(name, iv, col, x, accs)
            self.play(FadeIn(lab), run_time=0.4)
            self.caption(caps[name], color=col, wait=0.8)
        self.caption("Count the half steps in each third.", color=HI, wait=1.2)
        self.ending("How many half steps are in each third of your chord?")
