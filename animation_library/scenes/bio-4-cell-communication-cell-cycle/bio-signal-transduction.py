import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-signal-transduction",
    "title": "Signal transduction: reception, cascade, response",
    "courses": ["AP Biology"],
    "unit": "Bio 4: Cell Communication and Cell Cycle",
    "ced_topics": ["4.1", "4.2", "4.3"],
    "concept": "A ligand binds a specific receptor, which changes shape and starts a transduction pathway; second messengers such as cAMP and a phosphorylation cascade of protein kinases relay and amplify the signal, so one binding event leads to a large cellular response",
    "description": "Epinephrine (a triangle) binds a membrane receptor; the receptor's shape changes and an activated G protein slides to adenylyl cyclase. Three cAMP second messengers appear, each activates three protein kinases (9), each of which leads to three more products (27 glucose molecules from glycogen), drawn as a branching tree: reception, transduction, response, with amplification at each level.",
    "tags": ["signal transduction", "ligand and receptor", "G protein coupled receptor", "second messenger cAMP", "phosphorylation cascade", "protein kinase", "amplification", "reception transduction response", "epinephrine glycogen breakdown", "cell signaling"],
    "aliases": ["what are the three stages of cell signaling", "why does a signal get amplified", "what does a second messenger do"],
    "example": "epinephrine → receptor → G protein → adenylyl cyclase → cAMP → kinases → glycogen breakdown (1 → 3 → 9 → 27)",
}


class BioSignalTransduction(BoardScene):
    def construct(self):
        self.title("Signal transduction")
        my = 1.55
        mem = VGroup(Line([-4.8, my + 0.18, 0], [6.6, my + 0.18, 0], color=GREY_B, stroke_width=4),
                     Line([-4.8, my - 0.18, 0], [6.6, my - 0.18, 0], color=GREY_B, stroke_width=4))
        stages = VGroup(T("reception", SMALL, C3).move_to([-5.7, 2.5, 0]),
                        T("transduction", SMALL, C1).move_to([-5.7, 0.2, 0]),
                        T("response", SMALL, C2).move_to([-5.7, -2.0, 0]))
        rec = RoundedRectangle(width=0.7, height=1.5, corner_radius=0.2, color=C4, stroke_width=3).set_fill(C4, 0.45)
        rec.move_to([-3.8, my, 0])
        self.play(Create(mem), FadeIn(rec), run_time=1.0)
        lig = Triangle(color=C3, fill_opacity=0.9).scale(0.28).rotate(PI).move_to([-3.8, 2.9, 0])
        ll = T("signal (epinephrine)", 24, C3).next_to(lig, RIGHT, buff=0.25)
        self.play(FadeIn(lig), Write(ll), Write(stages[0]))
        self.play(lig.animate.move_to([-3.8, my + 0.95, 0]), run_time=0.8)
        self.caption("Reception: the signal binds a specific receptor.", wait=0.8)

        gp = box("G", C1, SMALL, width=0.7, height=0.55, fill=0.4).move_to([-2.9, my - 0.55, 0])
        ac = RoundedRectangle(width=1.0, height=1.1, corner_radius=0.2, color=C1, stroke_width=3).set_fill(C1, 0.35)
        ac.move_to([-1.0, my, 0])
        acl = T("adenylyl cyclase", 22, C1).next_to(ac, UP, buff=0.12)
        self.play(FadeIn(ac), Write(acl), FadeIn(gp))
        self.play(rec.animate.set_fill(HI, 0.6), Rotate(rec, 0.15), run_time=0.5)
        self.play(gp.animate.move_to([-1.0, my - 0.85, 0]), run_time=0.9)
        self.play(ac.animate.set_fill(HI, 0.5), Write(stages[1]))
        self.caption("The receptor changes shape and activates a G protein.", wait=0.8)

        layers = [(0.2, 3, C1, 0.13, "cAMP"), (-0.85, 9, C4, 0.1, "kinases"), (-2.0, 27, C2, 0.08, "glucose")]
        cx = 0.6
        prev = [ac.get_bottom() + DOWN * 0.3]
        tree = VGroup()
        for li, (y, n, col, r, name) in enumerate(layers):
            gap = 6.6 / max(n - 1, 1) if n > 3 else 1.9
            xs = [cx + (i - (n - 1) / 2) * gap for i in range(n)]
            dots = VGroup(*[Dot([x, y, 0], radius=r, color=col) for x in xs])
            lines = VGroup()
            for i, d in enumerate(dots):
                parent = prev[i // (n // len(prev))] if len(prev) > 1 else prev[0]
                lines.add(Line(parent, d.get_center(), color=GREY_C, stroke_width=1.5))
            lab = T(name, SMALL, col).move_to([5.6, y, 0])
            self.play(Create(lines), LaggedStart(*[GrowFromCenter(d) for d in dots], lag_ratio=0.03),
                      Write(lab), run_time=1.0)
            tree.add(lines, dots, lab)
            prev = [d.get_center() for d in dots]
            if li == 0:
                self.caption("cAMP, a second messenger, relays the signal inside.", wait=0.8)
            elif li == 1:
                self.caption("Kinases phosphorylate the next proteins: a cascade.", wait=0.8)
        self.play(Write(stages[2]))
        self.caption("Response: glycogen is broken down into glucose.", wait=0.8)
        amp = T("1 → 3 → 9 → 27", MID, HI).move_to([3.9, 2.55, 0])
        self.play(Write(amp))
        self.caption("Every step multiplies: one signal, a big response.", wait=1.4)
        self.ending("Which step of the pathway changes in your problem?")
