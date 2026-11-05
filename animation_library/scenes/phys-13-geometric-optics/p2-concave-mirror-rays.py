import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "p2-concave-mirror-rays",
    "title": "Ray diagram for a concave mirror",
    "courses": ["AP Physics 2"],
    "unit": "Phys 13: Geometric Optics",
    "ced_topics": ["13.2"],
    "concept": "Principal rays locate the image formed by a concave (converging) mirror: a ray parallel to the axis reflects through F, a ray through F reflects parallel, and a ray to the vertex reflects at an equal angle; 1/f = 1/do + 1/di gives the same image",
    "description": "An arrow stands 15 cm in front of a concave mirror with f = 10 cm (between F and C). The parallel ray reflects back through F, the ray through F returns parallel, and the ray to the vertex reflects at an equal angle below the axis. They cross 30 cm in front of the mirror, where an inverted image twice as tall grows. A panel solves 1/10 = 1/15 + 1/di for di = 30 cm and M = −2.",
    "tags": ["concave mirror", "ray diagram mirror", "converging mirror", "focal point", "center of curvature", "mirror equation", "real inverted image", "magnification", "law of reflection", "principal rays mirror"],
    "aliases": ["how do I draw a ray diagram for a concave mirror", "where is the image for an object between F and C", "how do I use the mirror equation"],
    "example": "f = 10 cm, object at 15 cm: image at 30 cm, M = −2",
}


class P2ConcaveMirrorRays(BoardScene):
    def construct(self):
        self.title("Concave mirror ray diagram")
        s, xm, y0 = 0.2, 2.1, 0.2
        X = lambda cm: xm - s * cm   # cm in front of the mirror
        axis = Line([-6.6, y0, 0], [xm, y0, 0], color=GREY_B, stroke_width=2)
        Rv = 12.0
        mirror = Arc(radius=Rv, start_angle=-0.2, angle=0.4, color=C1, stroke_width=5).move_arc_center_to([xm - Rv, y0, 0])
        hatch = VGroup(*[Line(mirror.point_from_proportion(t), mirror.point_from_proportion(t) + RIGHT * 0.2 + UP * 0.15,
                              color=C1, stroke_width=2) for t in np.linspace(0.03, 0.97, 14)])
        marks = VGroup()
        for cm, lab in [(10, "F"), (20, "C")]:
            marks.add(Dot([X(cm), y0, 0], radius=0.06, color=GREY_A), T(lab, 22, GREY_A).next_to([X(cm), y0, 0], DOWN, buff=0.12))
        h = 0.9
        tip = np.array([X(15), y0 + h, 0])
        obj = Arrow([X(15), y0, 0], tip, buff=0, color=C2, stroke_width=7, max_tip_length_to_length_ratio=0.3)
        self.play(Create(axis), Create(mirror), FadeIn(hatch), FadeIn(marks), GrowArrow(obj), run_time=1.0)
        self.caption("Object 15 cm from a concave mirror, f = 10 cm.", wait=1.0)
        xe = -5.0

        def ray(pts, col):
            return VMobject(color=col, stroke_width=3).set_points_as_corners([np.array(p, dtype=float) for p in pts])
        ext = lambda a, b, x: a + (b - a) * (x - a[0]) / (b[0] - a[0])
        p1 = np.array([xm, y0 + h, 0])
        r1 = ray([tip, p1, ext(p1, np.array([X(10), y0, 0]), xe)], HI)
        p2 = ext(tip, np.array([X(10), y0, 0]), xm)
        r2 = ray([tip, p2, [xe, p2[1], 0]], C4)
        v = np.array([xm, y0, 0])
        refl = v + (np.array([tip[0], 2 * y0 - tip[1], 0]) - v)
        r3 = ray([tip, v, ext(v, refl, xe)], C3)
        self.play(Create(r1), run_time=1.3)
        self.caption("Parallel ray reflects back through F.", color=HI, wait=0.6)
        self.play(Create(r2), run_time=1.3)
        self.caption("Ray through F reflects back parallel.", color=C4, wait=0.6)
        self.play(Create(r3), run_time=1.3)
        self.caption("Ray to the center: equal angles to the axis.", color=C3, wait=0.6)
        img = np.array([X(30), y0 - 2 * h, 0])
        im = Arrow([img[0], y0, 0], img, buff=0, color=C2, stroke_width=7, max_tip_length_to_length_ratio=0.2)
        self.play(Flash(img, color=HI), GrowArrow(im))
        panel = side_panel(T("1/f = 1/do + 1/di", SMALL, HI), T("1/10 = 1/15 + 1/di", SMALL), T("di = +30 cm", SMALL, C2),
                           T("M = −di/do = −2", SMALL, C2), center_x=4.8, width=3.4, top=2.6, buff=0.35)
        self.play(Write(panel), run_time=1.5)
        self.caption("Real, inverted, twice as tall, 30 cm out.", color=C2, wait=1.6)
        self.ending("Is your object beyond C, between C and F, or inside F?")
