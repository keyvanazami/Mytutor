import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-age-structure-diagrams",
    "title": "Age structure diagrams: reading the shape",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 3: Populations",
    "ced_topics": ["3.6", "3.7"],
    "concept": "An age structure diagram shows how many males and females are in each age group; a wide base (many people under 15) means rapid future growth, straight sides mean a stable population and a narrow base means decline",
    "description": "Three age structure diagrams grow bar by bar from the centre line (males left, females right): a pyramid with a wide base (rapid growth), a column with straight sides (stable) and an urn with a narrow base (declining). The 0 to 14 bars glow, and in the pyramid the large young cohort slides up the diagram to show population momentum when they reach reproductive age.",
    "tags": ["age structure diagram", "population pyramid", "rapid growth", "stable population", "declining population", "pre-reproductive age group", "population momentum", "total fertility rate", "wide base", "age cohorts"],
    "aliases": ["how to read an age structure diagram", "what does a wide base on a population pyramid mean", "which country is growing fastest from its pyramid"],
    "example": "pyramid (rapid growth), column (stable), urn (declining)",
}


class EnvsciAgeStructureDiagrams(BoardScene):
    def construct(self):
        self.title("Age structure diagrams")
        shapes = [
            ([1.5, 1.3, 1.1, 0.9, 0.7, 0.5, 0.35, 0.2], "rapid growth", C3),
            ([0.9, 0.9, 0.88, 0.86, 0.82, 0.75, 0.6, 0.35], "stable", C2),
            ([0.55, 0.65, 0.78, 0.88, 0.9, 0.85, 0.7, 0.45], "declining", C1),
        ]
        h, y0 = 0.5, -1.85
        diagrams = []
        for k, (ws, name, col) in enumerate(shapes):
            cx = -4.3 + 4.3 * k
            bars = VGroup()
            for i, w in enumerate(ws):
                y = y0 + i * h
                m = Rectangle(width=w, height=h - 0.06, stroke_width=1.5, stroke_color=col, fill_color=col,
                              fill_opacity=0.55).move_to([cx - w / 2, y, 0])
                f = Rectangle(width=w, height=h - 0.06, stroke_width=1.5, stroke_color=col, fill_color=col,
                              fill_opacity=0.35).move_to([cx + w / 2, y, 0])
                bars.add(VGroup(m, f))
            axis = Line([cx, y0 - h / 2, 0], [cx, y0 + 8 * h - h / 2, 0], color=GREY_A, stroke_width=2)
            lab = T(name, MID, col).move_to([cx, -2.5, 0])
            diagrams.append((bars, axis, lab))
        mf = VGroup(T("male", 22, GREY_A).move_to([-5.4, 2.4, 0]), T("female", 22, GREY_A).move_to([-3.2, 2.4, 0]))
        ages = VGroup(T("old", 22, GREY_A).move_to([-6.45, y0 + 7 * h, 0]), T("young", 22, GREY_A).move_to([-6.3, y0 - 0.45, 0]))
        bars, axis, lab = diagrams[0]
        self.play(Create(axis), FadeIn(mf), FadeIn(ages), run_time=0.6)
        self.play(LaggedStart(*[GrowFromEdge(b[0], RIGHT) for b in bars], lag_ratio=0.1),
                  LaggedStart(*[GrowFromEdge(b[1], LEFT) for b in bars], lag_ratio=0.1), run_time=1.4)
        self.play(FadeIn(lab), run_time=0.4)
        self.caption("Each bar: males left, females right, by age.", wait=0.6)
        for bars2, axis2, lab2 in diagrams[1:]:
            self.play(Create(axis2), run_time=0.3)
            self.play(LaggedStart(*[GrowFromEdge(b[0], RIGHT) for b in bars2], lag_ratio=0.08),
                      LaggedStart(*[GrowFromEdge(b[1], LEFT) for b in bars2], lag_ratio=0.08), FadeIn(lab2), run_time=1.2)
        self.caption("Look at the base: ages 0 to 14.", color=HI, wait=0.3)
        bases = [VGroup(*d[0][:2]) for d in diagrams]
        boxes = VGroup(*[SurroundingRectangle(b, color=HI, buff=0.06) for b in bases])
        self.play(Create(boxes), run_time=0.8)
        self.caption("Wide base: many future parents → fast growth.", color=C3, wait=0.6)
        self.caption("Straight sides: stable. Narrow base: shrinking.", wait=0.6)
        self.play(FadeOut(boxes), run_time=0.3)
        young = VGroup(*[b.copy() for b in diagrams[0][0][:2]]).set_color(HI)
        self.play(young.animate.shift(UP * 2 * h * 2), run_time=1.6)
        self.caption("Those children reach parenting age: momentum.", color=HI, wait=1.4)
        self.ending("How wide is the base of your diagram?")
