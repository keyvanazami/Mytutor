import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-mutations",
    "title": "Point mutations and frameshifts",
    "courses": ["AP Biology"],
    "unit": "Bio 6: Gene Expression and Regulation",
    "ced_topics": ["6.7"],
    "concept": "A substitution changes one codon and may change one amino acid (missense), none (silent, because the code is redundant) or create an early stop codon (nonsense); inserting or deleting a base shifts the reading frame and changes every codon after it",
    "description": "The mRNA AUG GAG UUC CGA codes Met–Glu–Phe–Arg. Copies below are mutated one at a time: GAG → GUG gives Val instead of Glu (missense, the sickle-cell change); UUC → UUU still gives Phe (silent); CGA → UGA becomes a stop codon (nonsense); inserting an A after AUG regroups the codons into AUG AGA GUU CCG and the protein becomes Met–Arg–Val–Pro (frameshift).",
    "tags": ["mutations", "point mutation", "substitution", "missense mutation", "silent mutation", "nonsense mutation", "frameshift mutation", "insertion and deletion", "reading frame", "sickle cell"],
    "aliases": ["which mutation is most harmful", "what is a frameshift mutation", "why does a silent mutation not change the protein"],
    "example": "AUG GAG UUC CGA (Met–Glu–Phe–Arg) mutated four ways",
}

XS = [-3.0, -0.8, 1.4, 3.6]


def strand(codons, aas, y, changed=(), stop_col=C3):
    g = VGroup()
    for i, (c, a) in enumerate(zip(codons, aas)):
        col = C3 if i in changed else C2
        b = box(c, col, MID, width=1.75, height=0.75, fill=0.3).move_to([XS[i], y, 0])
        t = T(a, MID, (C3 if i in changed else CHALK)).move_to([XS[i], y - 0.8, 0])
        g.add(VGroup(b, t))
    return g


class BioMutations(BoardScene):
    def construct(self):
        self.title("Mutations: substitutions and frameshifts")
        orig = strand(["AUG", "GAG", "UUC", "CGA"], ["Met", "Glu", "Phe", "Arg"], 1.9)
        ol = T("original", SMALL, GREY_A).move_to([-5.6, 1.9, 0])
        self.play(LaggedStart(*[FadeIn(c) for c in orig], lag_ratio=0.15), Write(ol), run_time=1.2)
        self.caption("Each 3-base codon codes one amino acid.", wait=0.6)

        y = -0.75
        cases = [
            ("missense", ["AUG", "GUG", "UUC", "CGA"], ["Met", "Val", "Phe", "Arg"], (1,),
             "Missense: one amino acid changes (sickle cell)."),
            ("silent", ["AUG", "GAG", "UUU", "CGA"], ["Met", "Glu", "Phe", "Arg"], (2,),
             "Silent: UUU still codes Phe; no change."),
            ("nonsense", ["AUG", "GAG", "UUC", "UGA"], ["Met", "Glu", "Phe", "STOP"], (3,),
             "Nonsense: an early stop codon cuts the protein."),
            ("frameshift", ["AUG", "AGA", "GUU", "CCG"], ["Met", "Arg", "Val", "Pro"], (1, 2, 3),
             "Insert one base: every codon after it shifts."),
        ]
        cur, lab = None, None
        for name, cod, aa, ch, cap in cases:
            new = strand(cod, aa, y, ch)
            nl = T(name, SMALL, C3).move_to([-5.6, y, 0])
            if cur is None:
                start = orig.copy()
                self.play(start.animate.move_to([orig.get_center()[0], y - 0.4, 0]), run_time=0.7)
                self.play(ReplacementTransform(start, new), Write(nl), run_time=0.9)
            else:
                if name == "frameshift":
                    base = strand(["AUG", "GAG", "UUC", "CGA"], ["Met", "Glu", "Phe", "Arg"], y)
                    self.play(ReplacementTransform(cur, base), ReplacementTransform(lab, nl), run_time=0.6)
                    ins = T("+A", BIG, HI).move_to([(XS[0] + XS[1]) / 2, y + 0.85, 0])
                    self.play(FadeIn(ins, shift=DOWN * 0.3))
                    self.play(FadeOut(ins), ReplacementTransform(base, new), run_time=1.0)
                    tail = T("A …", MID, C3).move_to([5.4, y, 0])
                    self.play(FadeIn(tail))
                    cur, lab = new, nl
                    self.caption(cap, wait=1.4)
                    continue
                self.play(ReplacementTransform(cur, new), ReplacementTransform(lab, nl), run_time=0.9)
            cur, lab = new, nl
            self.caption(cap, wait=1.1)
        self.ending("Does your mutation shift the reading frame?")
