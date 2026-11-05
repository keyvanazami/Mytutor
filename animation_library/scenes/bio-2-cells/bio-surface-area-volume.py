import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "bio-surface-area-volume",
    "title": "Cell size: surface area to volume ratio",
    "courses": ["AP Biology"],
    "unit": "Bio 2: Cells",
    "ced_topics": ["2.2"],
    "concept": "As a cell gets bigger its volume (need for exchange) grows as the cube of its size but its surface area (place for exchange) only as the square, so the surface area to volume ratio falls; small cells, or a big volume split into many small cells or folded membranes, exchange materials more efficiently",
    "description": "Cubes of side 1, 2 and 4 appear and a table fills in: surface area 6, 24, 96; volume 1, 8, 64; SA:V 6, 3, 1.5. The ratio column is highlighted as it halves each time the side doubles. Then the big cube is cut into 8 cubes of side 2: the same volume 64 now has surface area 192, so SA:V goes back up to 3.",
    "tags": ["surface area to volume ratio", "cell size", "why cells are small", "SA:V", "surface area 6s²", "volume s³", "exchange with environment", "diffusion efficiency", "cell division and size", "microvilli and folding"],
    "aliases": ["why are cells so small", "how to calculate surface area to volume ratio", "which cell exchanges materials faster"],
    "example": "cubes of side 1, 2, 4: SA:V = 6, 3, 1.5; eight side-2 cubes: 192/64 = 3",
}


def cube(s, unit=0.6, color=C1):
    a = s * unit
    d = np.array([0.4, 0.3, 0]) * a
    front = Square(a, color=color, stroke_width=3).set_fill(color, 0.35)
    top = Polygon(front.get_corner(UL), front.get_corner(UR), front.get_corner(UR) + d, front.get_corner(UL) + d,
                  color=color, stroke_width=3).set_fill(color, 0.55)
    side = Polygon(front.get_corner(UR), front.get_corner(DR), front.get_corner(DR) + d, front.get_corner(UR) + d,
                   color=color, stroke_width=3).set_fill(color, 0.2)
    return VGroup(side, top, front)


class BioSurfaceAreaVolume(BoardScene):
    def construct(self):
        self.title("Surface area to volume ratio")
        rows = [["side", "surface area", "volume", "SA : V"],
                ["1", "6", "1", "6 : 1"],
                ["2", "24", "8", "3 : 1"],
                ["4", "96", "64", "1.5 : 1"],
                ["8 cubes of 2", "192", "64", "3 : 1"]]
        tab, cells = grid_table(rows, size=30, row_height=0.72)
        fit_width(tab, 6.7)
        tab.move_to([3.3, 0.75, 0])
        lines, texts = tab
        self.play(Create(lines), *[Write(c) for c in cells[0]], run_time=1.0)
        for r in range(1, 5):
            for c in cells[r]:
                c.set_opacity(0)
        formula = T("SA = 6s²    V = s³", SMALL, C2).next_to(tab, DOWN, buff=0.3)
        self.play(Write(formula))
        xs = [-6.2, -5.0, -2.5]
        cubes = VGroup()
        for i, s in enumerate((1, 2, 4)):
            c = cube(s).move_to([xs[i], 0, 0])
            c.align_to([0, -1.3, 0], DOWN)
            lab = T(str(s), SMALL, GREY_A).next_to(c[2], DOWN, buff=0.15)
            cubes.add(VGroup(c, lab))
            self.play(FadeIn(c, scale=0.6), Write(lab), run_time=0.6)
            self.play(*[c_.animate.set_opacity(1) for c_ in cells[i + 1]], run_time=0.6)
        self.caption("Double the side: area ×4 but volume ×8.", wait=1.4)
        hl = SurroundingRectangle(VGroup(cells[1][3], cells[3][3]), color=C3, buff=0.12)
        self.play(Create(hl))
        self.caption("So SA:V halves each time the cell gets bigger.", wait=1.4)
        self.caption("Less membrane per unit of cytoplasm to feed.", wait=1.0)

        big = cubes[2][0]
        front = big[2]
        cuts = VGroup(
            Line(front.get_top(), front.get_bottom(), color=HI, stroke_width=4),
            Line(front.get_left(), front.get_right(), color=HI, stroke_width=4),
        )
        tmid = Line((big[1].get_vertices()[0] + big[1].get_vertices()[1]) / 2,
                    (big[1].get_vertices()[2] + big[1].get_vertices()[3]) / 2, color=HI, stroke_width=4)
        smid = Line((big[0].get_vertices()[0] + big[0].get_vertices()[1]) / 2,
                    (big[0].get_vertices()[2] + big[0].get_vertices()[3]) / 2, color=HI, stroke_width=4)
        def mid_line(poly, i, j, k, l):
            v = poly.get_vertices()
            return Line((v[i] + v[j]) / 2, (v[k] + v[l]) / 2, color=HI, stroke_width=4)
        more = VGroup(mid_line(big[1], 1, 2, 3, 0), mid_line(big[0], 1, 2, 3, 0))
        self.play(FadeOut(hl), Create(cuts), Create(tmid), Create(smid), Create(more), run_time=1.0)
        self.play(*[c_.animate.set_opacity(1) for c_ in cells[4]], run_time=0.8)
        hl2 = SurroundingRectangle(cells[4][3], color=C2, buff=0.12)
        self.play(Create(hl2))
        self.caption("Same volume split into small cubes: SA:V back to 3.", wait=1.6)
        self.ending("Which cell in your problem has the larger SA:V?")
