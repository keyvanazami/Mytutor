import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-transcription-translation",
    "title": "Transcription and translation: DNA → mRNA → protein",
    "courses": ["AP Biology"],
    "unit": "Bio 6: Gene Expression and Regulation",
    "ced_topics": ["6.3", "6.4"],
    "concept": "RNA polymerase reads the DNA template strand 3′ → 5′ and builds a complementary mRNA 5′ → 3′ (U instead of T); a ribosome reads the mRNA one codon at a time, tRNAs with complementary anticodons bring the matching amino acids, peptide bonds join them, and a stop codon releases the polypeptide",
    "description": "The template strand 3′-TAC GGA CTT ATC-5′ is read by a moving RNA polymerase and the mRNA 5′-AUG CCU GAA UAG-3′ appears under it codon by codon. The mRNA drops to a ribosome: a tRNA with anticodon UAC brings Met, one with GGA brings Pro, the chain moves onto the newer tRNA and the ribosome slides one codon; CUU brings Glu; at the stop codon UAG the chain Met–Pro–Glu is released.",
    "tags": ["transcription", "translation", "central dogma", "mRNA codons", "tRNA anticodon", "RNA polymerase", "ribosome", "genetic code", "start codon AUG", "stop codon"],
    "aliases": ["how do you get the mRNA from the DNA", "how do codons and anticodons pair", "how to translate mRNA into amino acids"],
    "example": "template 3′-TAC GGA CTT ATC-5′ → mRNA 5′-AUG CCU GAA UAG-3′ → Met–Pro–Glu–stop",
}

XS = [-2.4, -0.8, 0.8, 2.4]


def seq(codons, y, color, size=34):
    return VGroup(*[Text(c, font="monospace", font_size=size, color=color).move_to([XS[i], y, 0])
                    for i, c in enumerate(codons)])


class BioTranscriptionTranslation(BoardScene):
    def construct(self):
        self.title("Transcription and translation")
        dna = seq(["TAC", "GGA", "CTT", "ATC"], 2.3, C1)
        d_end = VGroup(T("3′", SMALL, C1).next_to(dna, LEFT, buff=0.35), T("5′", SMALL, C1).next_to(dna, RIGHT, buff=0.35))
        dl = T("DNA template", SMALL, C1).move_to([-5.3, 2.3, 0])
        self.play(Write(dna), Write(d_end), Write(dl), run_time=1.0)
        mrna = seq(["AUG", "CCU", "GAA", "UAG"], 1.55, C2)
        m_end = VGroup(T("5′", SMALL, C2).next_to(mrna, LEFT, buff=0.35), T("3′", SMALL, C2).next_to(mrna, RIGHT, buff=0.35))
        ml = T("mRNA", SMALL, C2).move_to([-5.3, 1.55, 0])
        pol = Ellipse(width=1.5, height=1.45, color=C4, stroke_width=3).set_fill(C4, 0.25).move_to([XS[0], 1.92, 0])
        self.play(FadeIn(pol), Write(ml), Write(m_end[0]))
        for i in range(4):
            self.play(pol.animate.move_to([XS[i], 1.92, 0]), FadeIn(mrna[i], shift=DOWN * 0.2), run_time=0.55)
        self.play(FadeOut(pol), Write(m_end[1]))
        self.caption("Transcription: mRNA pairs with the template, U for T.", wait=1.0)

        self.play(FadeOut(VGroup(dna, d_end, dl)), VGroup(mrna, m_end, ml).animate.shift(DOWN * 3.15), run_time=1.0)
        my = 1.55 - 3.15
        ribo = RoundedRectangle(width=3.3, height=1.9, corner_radius=0.5, color=GREY_B, stroke_width=3).set_fill(GREY_B, 0.18)
        ribo.move_to([(XS[0] + XS[1]) / 2, my + 0.55, 0])
        self.play(FadeIn(ribo))
        self.caption("Translation: the ribosome reads one codon at a time.", wait=0.4)

        def trna(anti, aa, i, col):
            b = box(anti, col, 26, width=1.15, height=0.5, fill=0.3)
            b.move_to([XS[i], my + 0.65, 0])
            c = Circle(0.4, color=col, stroke_width=3).set_fill(col, 0.5).move_to([XS[i], my + 1.35, 0])
            ct = T(aa, 24).move_to(c)
            return VGroup(b, VGroup(c, ct))

        t1 = trna("UAC", "Met", 0, C3)
        t2 = trna("GGA", "Pro", 1, C1)
        t3 = trna("CUU", "Glu", 2, C4)
        for t in (t1, t2):
            self.play(FadeIn(t, shift=DOWN * 1.2), mrna[[t1, t2].index(t)].animate.set_color(HI), run_time=0.8)
        self.caption("tRNA anticodons pair with codons: Met, then Pro.", wait=0.6)
        ch_y = my + 1.35
        self.play(t1[1].animate.move_to([XS[1] - 0.6, ch_y + 0.65, 0]), run_time=0.7)
        bond1 = Line(t1[1].get_center(), t2[1].get_center(), color=HI, stroke_width=4)
        self.play(Create(bond1), run_time=0.4)
        self.play(FadeOut(t1[0], shift=UP), ribo.animate.shift(RIGHT * 1.6), run_time=0.8)
        self.play(FadeIn(t3, shift=DOWN * 1.2), mrna[2].animate.set_color(HI), run_time=0.8)
        chain = VGroup(t1[1], bond1, t2[1])
        self.play(chain.animate.shift(RIGHT * 1.6 + UP * 0.65 + LEFT * 0.6), run_time=0.7)
        bond2 = Line(t2[1].get_center(), t3[1].get_center(), color=HI, stroke_width=4)
        self.play(Create(bond2), run_time=0.4)
        self.caption("Peptide bonds join the amino acids into a chain.", wait=0.6)
        self.play(FadeOut(t2[0], shift=UP), ribo.animate.shift(RIGHT * 1.6), run_time=0.8)
        self.play(mrna[3].animate.set_color(C3))
        stop = T("stop", SMALL, C3).move_to([XS[3], my + 0.65, 0])
        self.play(FadeIn(stop, shift=DOWN))
        poly = VGroup(chain, bond2, t3[1])
        self.play(FadeOut(t3[0]), poly.animate.move_to([-3.6, 1.6, 0]), run_time=1.0)
        name = T("Met – Pro – Glu", MID, HI).next_to(poly, RIGHT, buff=0.5)
        self.play(Write(name))
        self.caption("A stop codon ends it: the polypeptide is released.", wait=1.3)
        self.ending("Which codons are in your mRNA, and what do they code?")
