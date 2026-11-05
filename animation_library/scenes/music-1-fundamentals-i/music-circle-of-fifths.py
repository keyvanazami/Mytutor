import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "music-circle-of-fifths",
    "title": "The circle of fifths and major key signatures",
    "courses": ["AP Music Theory"],
    "unit": "Music 1: Music Fundamentals I: Pitch, Major Scales and Key Signatures, Rhythm, Meter, and Expressive Elements",
    "ced_topics": ["1.5"],
    "concept": "Moving clockwise around the circle of fifths, each major key is a perfect fifth higher and adds one sharp (in the order F C G D A E B); moving counterclockwise, each key is a fifth lower and adds one flat (in the order B E A D G C F); relative minors share the same key signature",
    "description": "Twelve major keys are placed around a circle with C at the top. A highlight walks clockwise C → G → D → A → E → B → F♯ while a side panel adds one sharp at a time in the order F♯ C♯ G♯ D♯ A♯ E♯. Then it walks counterclockwise C → F → B♭ → E♭ → A♭ → D♭ → G♭ adding flats B♭ E♭ A♭ D♭ G♭ C♭. Finally the inner ring of relative minor keys (a, e, b, ...) fades in, each sharing its major key's signature.",
    "tags": ["circle of fifths", "key signatures", "order of sharps", "order of flats", "major keys", "relative minor", "perfect fifth", "how many sharps", "enharmonic keys", "key signature identification"],
    "aliases": ["how many sharps are in E major", "what is the order of flats", "how does the circle of fifths work"],
    "example": "G = 1♯, D = 2♯ ... F♯ = 6♯; F = 1♭, B♭ = 2♭ ... G♭ = 6♭",
}


class MusicCircleOfFifths(BoardScene):
    def construct(self):
        self.title("The circle of fifths")
        center, R, r = np.array([-2.6, -0.15, 0]), 2.35, 1.45
        majors = ["C", "G", "D", "A", "E", "B", "F♯/G♭", "D♭", "A♭", "E♭", "B♭", "F"]
        minors = ["a", "e", "b", "f♯", "c♯", "g♯", "e♭", "b♭", "f", "c", "g", "d"]

        def pos(k, rad):
            a = PI / 2 - k * TAU / 12
            return center + rad * np.array([np.cos(a), np.sin(a), 0])
        ring = Circle(radius=R, color=GREY_D, stroke_width=2).move_to(center)
        labs = VGroup(*[T(m, SMALL if len(m) < 3 else 22, CHALK).move_to(pos(k, R)) for k, m in enumerate(majors)])
        bgs = VGroup(*[Circle(radius=0.36, stroke_width=0).set_fill(BOARD, 1).move_to(pos(k, R)) for k in range(12)])
        self.play(Create(ring), FadeIn(bgs), FadeIn(labs), run_time=1)
        hl = Circle(radius=0.4, color=HI, stroke_width=4).move_to(pos(0, R))
        self.play(Create(hl))
        self.caption("C major: no sharps or flats.", wait=0.6)
        sharps = ["F♯", "C♯", "G♯", "D♯", "A♯", "E♯"]
        head = T("sharps added:", SMALL, C3).move_to([3.9, 2.4, 0])
        sh = VGroup(*[T(s, MID, C3) for s in sharps]).arrange(RIGHT, buff=0.22).next_to(head, DOWN, buff=0.25)
        fit_width(sh, 5.0)
        count = T("", SMALL)
        self.play(FadeIn(head))
        for k in range(1, 7):
            new_count = T(f"{majors[k].split('/')[0]} major: {k}♯", SMALL, C3).next_to(sh, DOWN, buff=0.3)
            self.play(hl.animate.move_to(pos(k, R)), FadeIn(sh[k - 1]), labs[k].animate.set_color(C3),
                      ReplacementTransform(count, new_count) if k > 1 else FadeIn(new_count), run_time=0.55)
            count = new_count
            if k == 1:
                self.caption("Clockwise: up a fifth, one more sharp.", color=C3, wait=0.5)
        self.wait(0.5)
        flats = ["B♭", "E♭", "A♭", "D♭", "G♭", "C♭"]
        head2 = T("flats added:", SMALL, C1).move_to([3.9, -0.4, 0])
        fl = VGroup(*[T(s, MID, C1) for s in flats]).arrange(RIGHT, buff=0.22).next_to(head2, DOWN, buff=0.25)
        fit_width(fl, 5.0)
        self.play(hl.animate.move_to(pos(0, R)), FadeIn(head2), run_time=0.6)
        count2 = None
        for j in range(1, 7):
            k = 12 - j
            name = majors[k % 12].split("/")[-1]
            new_count = T(f"{name} major: {j}♭", SMALL, C1).next_to(fl, DOWN, buff=0.3)
            anims = [hl.animate.move_to(pos(k % 12, R)), FadeIn(fl[j - 1])]
            if k % 12 != 6:
                anims.append(labs[k % 12].animate.set_color(C1))
            anims.append(ReplacementTransform(count2, new_count) if count2 is not None else FadeIn(new_count))
            self.play(*anims, run_time=0.55)
            count2 = new_count
            if j == 1:
                self.caption("Counterclockwise: down a fifth, one more flat.", color=C1, wait=0.5)
        self.wait(0.5)
        inner = VGroup(*[T(m, 24, C2).move_to(pos(k, r)) for k, m in enumerate(minors)])
        self.play(FadeOut(hl), LaggedStart(*[FadeIn(i) for i in inner], lag_ratio=0.06), run_time=1.2)
        self.caption("Inside: relative minors share the same signature.", color=C2, wait=1.4)
        self.ending("How many sharps or flats does your key have?")
