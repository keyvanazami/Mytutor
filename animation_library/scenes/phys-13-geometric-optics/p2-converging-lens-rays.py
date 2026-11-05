import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-converging-lens-rays",
    "title": "Ray diagram for a converging lens",
    "courses": ["AP Physics 2"],
    "unit": "Phys 13: Geometric Optics",
    "ced_topics": ["13.4"],
    "concept": "Three principal rays locate the image formed by a thin converging lens: a ray parallel to the axis refracts through the far focal point, a ray through the center goes straight, and a ray through the near focal point leaves parallel; the thin lens equation 1/f = 1/do + 1/di and M = −di/do give the same answer",
    "description": "An arrow stands 30 cm from a converging lens with f = 10 cm. The parallel ray, the central ray and the focal ray are drawn one by one and cross 15 cm behind the lens, where an inverted image half as tall grows. A panel solves 1/10 = 1/30 + 1/di for di = 15 cm and M = −15/30 = −0.5: real, inverted, smaller.",
    "tags": ["ray diagram", "converging lens", "convex lens", "principal rays", "thin lens equation", "focal point", "real image", "inverted image", "magnification", "image distance"],
    "aliases": ["how do I draw a ray diagram for a lens", "where does the image form for a convex lens", "how do I use the thin lens equation"],
    "example": "f = 10 cm, object at 30 cm: image at 15 cm, M = −0.5",
}


class P2ConvergingLensRays(BoardScene):
    def construct(self):
        self.title("Converging lens ray diagram")
        s, x0, y0 = 0.15, -0.8, 0.0   # screen units per cm, lens x, axis y
        X = lambda cm: x0 + s * cm
        axis = Line([-6.6, y0, 0], [3.0, y0, 0], color=GREY_B, stroke_width=2)
        lens = Ellipse(width=0.45, height=4.4, color=C1, stroke_width=3).set_fill(C1, 0.2).move_to([x0, y0, 0])
        marks = VGroup()
        for cm, lab in [(-10, "F"), (10, "F"), (-20, "2F"), (20, "2F")]:
            marks.add(Dot([X(cm), y0, 0], radius=0.06, color=GREY_A), T(lab, 22, GREY_A).next_to([X(cm), y0, 0], DOWN, buff=0.12))
        h = 1.6
        obj = Arrow([X(-30), y0, 0], [X(-30), y0 + h, 0], buff=0, color=C2, stroke_width=7, max_tip_length_to_length_ratio=0.2)
        self.play(Create(axis), FadeIn(lens), FadeIn(marks), GrowArrow(obj), run_time=1.0)
        self.caption("Object 30 cm from a lens with f = 10 cm.", wait=1.0)
        tip = np.array([X(-30), y0 + h, 0])
        img = np.array([X(15), y0 - h / 2, 0])

        def ray(pts, col):
            return VMobject(color=col, stroke_width=3).set_points_as_corners([np.array(p, dtype=float) for p in pts])
        ext = lambda a, b, x: a + (b - a) * (x - a[0]) / (b[0] - a[0])
        p1 = np.array([x0, y0 + h, 0])
        r1 = ray([tip, p1, ext(p1, np.array([X(10), y0, 0]), 2.9)], HI)
        r2 = ray([tip, ext(tip, np.array([x0, y0, 0]), 2.9)], C3)
        p3 = ext(tip, np.array([X(-10), y0, 0]), x0)
        r3 = ray([tip, p3, [2.9, p3[1], 0]], C4)
        self.play(Create(r1), run_time=1.3)
        self.caption("Parallel ray: bends through the far F.", color=HI, wait=0.6)
        self.play(Create(r2), run_time=1.3)
        self.caption("Center ray: goes straight through.", color=C3, wait=0.6)
        self.play(Create(r3), run_time=1.3)
        self.caption("Ray through near F: leaves parallel.", color=C4, wait=0.6)
        im = Arrow([img[0], y0, 0], img, buff=0, color=C2, stroke_width=7, max_tip_length_to_length_ratio=0.3)
        self.play(Flash(img, color=HI), GrowArrow(im))
        panel = side_panel(T("1/f = 1/do + 1/di", SMALL, HI), T("1/10 = 1/30 + 1/di", SMALL), T("di = +15 cm", SMALL, C2),
                           T("M = −di/do = −0.5", SMALL, C2), center_x=5.0, width=3.4, top=2.4, buff=0.35)
        self.play(Write(panel), run_time=1.5)
        self.caption("Real, inverted, half size, 15 cm past the lens.", color=C2, wait=1.6)
        self.ending("Where is your object compared with the focal point?")
