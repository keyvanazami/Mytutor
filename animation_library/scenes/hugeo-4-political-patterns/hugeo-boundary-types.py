import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-boundary-types",
    "title": "Types of political boundaries: antecedent, subsequent, superimposed, relic",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 4: Political Patterns and Processes",
    "ced_topics": ["4.4"],
    "concept": "Boundaries are classified by when and how they were drawn relative to settlement: antecedent boundaries came before most people settled, subsequent boundaries were drawn after settlement along cultural divides, superimposed boundaries were imposed by outside powers ignoring existing cultures, and relic boundaries no longer function but still mark the landscape",
    "description": "Four panels animate in turn. Antecedent: a line is drawn across empty land, then settlements appear on both sides (e.g. much of the US-Canada border along the 49th parallel). Subsequent: two culture groups settle first, then a wiggly line is drawn along the divide between them. Superimposed: a straight line drawn by an outside power cuts through one culture group (e.g. many African borders set by European colonizers). Relic: a boundary line turns dashed and people cross it freely, though traces remain (e.g. the former East-West German border).",
    "tags": ["boundary types", "antecedent boundary", "subsequent boundary", "superimposed boundary", "relic boundary", "geometric boundary", "consequent boundary", "colonial borders", "Berlin Wall", "political boundaries"],
    "aliases": ["difference between antecedent and subsequent boundaries", "what is a superimposed boundary", "examples of relic boundaries"],
    "example": "antecedent: 49th parallel; superimposed: colonial African borders; relic: former East-West German border",
}


class HugeoBoundaryTypes(BoardScene):
    def construct(self):
        self.title("Types of boundaries")
        W, H = 6.1, 2.45
        centers = [np.array([-3.25, 1.45, 0]), np.array([3.25, 1.45, 0]), np.array([-3.25, -1.25, 0]), np.array([3.25, -1.25, 0])]
        names = [("antecedent", C1), ("subsequent", C2), ("superimposed", C3), ("relic", C4)]
        frames = VGroup(*[RoundedRectangle(width=W, height=H, corner_radius=0.12, color=GREY_D, stroke_width=2).move_to(c)
                          for c in centers])
        labels = VGroup(*[T(n, SMALL, col).move_to(c + np.array([-W / 2 + 0.25, H / 2 - 0.28, 0]), aligned_edge=LEFT)
                          for (n, col), c in zip(names, centers)])
        self.play(Create(frames), run_time=0.8)
        rng = np.random.default_rng(2)

        def cluster(c, n, spread, color):
            return VGroup(*[Dot(c + np.array([rng.uniform(-spread[0], spread[0]), rng.uniform(-spread[1], spread[1]), 0]),
                                radius=0.08, color=color) for _ in range(n)])
        # antecedent
        c = centers[0]
        line = Line(c + np.array([0, H / 2 - 0.55, 0]), c + np.array([0, -H / 2 + 0.15, 0]), color=CHALK, stroke_width=5)
        self.play(FadeIn(labels[0]), Create(line), run_time=0.8)
        st = VGroup(cluster(c + LEFT * 1.5 + DOWN * 0.2, 9, (0.9, 0.6), GREY_A), cluster(c + RIGHT * 1.5 + DOWN * 0.2, 9, (0.9, 0.6), GREY_A))
        self.play(LaggedStart(*[FadeIn(d) for d in st[0]], *[FadeIn(d) for d in st[1]], lag_ratio=0.03), run_time=0.9)
        self.caption("Antecedent: drawn first, people settle later.", color=C1, wait=0.9)
        # subsequent
        c = centers[1]
        g1 = cluster(c + LEFT * 1.4 + DOWN * 0.2, 10, (1.0, 0.6), C2)
        g2 = cluster(c + RIGHT * 1.4 + DOWN * 0.2, 10, (1.0, 0.6), HI)
        self.play(FadeIn(labels[1]), FadeIn(g1), FadeIn(g2), run_time=0.8)
        wig = VMobject(color=CHALK, stroke_width=5).set_points_smoothly(
            [c + np.array([x, y, 0]) for x, y in [(0.1, 0.65), (-0.25, 0.3), (0.2, -0.1), (-0.15, -0.5), (0.1, -1.05)]])
        self.play(Create(wig), run_time=0.8)
        self.caption("Subsequent: drawn after, along cultural lines.", color=C2, wait=0.9)
        # superimposed
        c = centers[2]
        g = cluster(c + DOWN * 0.2, 20, (2.0, 0.65), C3)
        self.play(FadeIn(labels[2]), FadeIn(g), run_time=0.8)
        straight = Line(c + np.array([0.6, H / 2 - 0.5, 0]), c + np.array([-0.3, -H / 2 + 0.15, 0]), color=CHALK, stroke_width=5)
        outside = T("outside power", 22, GREY_A).move_to(c + np.array([1.9, 0.85, 0]))
        self.play(FadeIn(outside), Create(straight), run_time=0.9)
        self.caption("Superimposed: forced on by outsiders, splitting a group.", color=C3, wait=1.0)
        # relic
        c = centers[3]
        old = Line(c + np.array([0, H / 2 - 0.55, 0]), c + np.array([0, -H / 2 + 0.15, 0]), color=CHALK, stroke_width=5)
        g3 = VGroup(cluster(c + LEFT * 1.5 + DOWN * 0.2, 8, (0.9, 0.6), C4), cluster(c + RIGHT * 1.5 + DOWN * 0.2, 8, (0.9, 0.6), C4))
        self.play(FadeIn(labels[3]), Create(old), FadeIn(g3), run_time=0.8)
        dashed = DashedLine(old.get_start(), old.get_end(), color=GREY_B, stroke_width=4, dash_length=0.15)
        self.play(ReplacementTransform(old, dashed), run_time=0.6)
        self.play(*[d.animate.shift(RIGHT * 1.2) for d in g3[0][:4]], *[d.animate.shift(LEFT * 1.2) for d in g3[1][:4]], run_time=1)
        self.caption("Relic: no longer works, but traces remain.", color=C4, wait=1.2)
        self.ending("When was the boundary in your question drawn?")
