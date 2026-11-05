import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-lorenz-gini",
    "title": "Lorenz curve and Gini coefficient",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 6: Market Failure and the Role of Government",
    "ced_topics": ["6.5"],
    "concept": "A Lorenz curve plots the cumulative share of income held by the poorest x percent of households; the farther it sags below the 45-degree line of perfect equality, the more unequal the distribution, and the Gini coefficient is the area between the two divided by the whole triangle under the equality line (0 = equal, 1 = one household has everything)",
    "description": "Quintile shares of 4, 9, 15, 23 and 49 percent are stacked into cumulative points 4, 13, 28, 51, 100 and joined into a Lorenz curve under the line of equality; area A between them and area B under the curve are shaded and Gini = A ÷ (A + B) ≈ 0.42; then a progressive tax and transfers pull the curve toward the diagonal and the Gini falls.",
    "tags": ["Lorenz curve", "Gini coefficient", "income inequality", "line of perfect equality", "quintiles", "cumulative percentage of income", "income distribution", "progressive tax", "transfer payments", "wealth inequality"],
    "aliases": ["how to read a Lorenz curve", "what does the Gini coefficient mean", "how to find the Gini from a graph"],
    "example": "quintile shares 4, 9, 15, 23, 49 percent; Gini ≈ 0.42",
}


class EconLorenzGini(BoardScene):
    def construct(self):
        self.title("Lorenz curve and Gini")
        ax = Axes(x_range=[0, 100, 20], y_range=[0, 100, 20], x_length=4.8, y_length=4.8,
                  axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": False, "include_numbers": False})
        ax.move_to([-2.9, 0.0, 0])
        xn = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(v, 0), DOWN, buff=0.1) for v in range(20, 101, 20)])
        yn = VGroup(*[T(str(v), 20, GREY_A).next_to(ax.c2p(0, v), LEFT, buff=0.1) for v in range(20, 101, 20)])
        xl = T("% of households (poorest first)", 20, GREY_A).next_to(xn, DOWN, buff=0.08)
        yl = T("% of income", 20, GREY_A).rotate(PI / 2).next_to(yn, LEFT, buff=0.12)
        self.play(Create(ax), FadeIn(xn), FadeIn(yn), FadeIn(xl), FadeIn(yl), run_time=0.8)
        eq = Line(ax.c2p(0, 0), ax.c2p(100, 100), color=GREY_A, stroke_width=4)
        eql = T("perfect equality", 22, GREY_A).next_to(ax.c2p(52, 58), UL, buff=0.05).rotate(PI / 4)
        self.play(Create(eq), FadeIn(eql))
        self.caption("If income were equal: 20% of people get 20%.", wait=0.8)

        cum = [0, 4, 13, 28, 51, 100]
        pts = [ax.c2p(20 * i, c) for i, c in enumerate(cum)]
        dots = VGroup(*[Dot(p, color=C1, radius=0.08) for p in pts])
        sh = side_panel(T("Shares by fifth:", SMALL), T("4, 9, 15, 23, 49 %", SMALL, C1),
                        T("running total:", SMALL), T("4, 13, 28, 51, 100", SMALL, C1), center_x=3.9, width=5.0)
        self.play(Write(sh[:2]))
        self.play(Write(sh[2:]), LaggedStart(*[FadeIn(d, scale=2) for d in dots], lag_ratio=0.2), run_time=1.4)
        lor = VMobject(color=C1, stroke_width=5).set_points_smoothly(pts)
        self.play(Create(lor), run_time=1.2)
        self.caption("Lorenz curve: the poorest 60% earn only 28%.", color=C1, wait=1.0)

        A = Polygon(*[ax.c2p(0, 0), ax.c2p(100, 100)] + [lor.point_from_proportion(1 - t) for t in np.linspace(0, 1, 60)],
                    stroke_width=0, fill_color=C3, fill_opacity=0.5)
        B = Polygon(*[lor.point_from_proportion(t) for t in np.linspace(0, 1, 60)] + [ax.c2p(100, 0)],
                    stroke_width=0, fill_color=C2, fill_opacity=0.35)
        al = T("A", MID, C3).move_to(ax.c2p(58, 40))
        bl = T("B", MID, C2).move_to(ax.c2p(75, 18))
        g = side_panel(T("Gini = A ÷ (A + B)", MID, HI), T("≈ 0.42", MID, HI), T("0 = equal, 1 = most unequal", SMALL),
                       center_x=3.9, width=5.0)
        self.play(FadeOut(sh), FadeIn(A), FadeIn(B), Write(al), Write(bl))
        self.play(Write(g))
        self.caption("The bigger area A, the more unequal the income.", color=C3, wait=1.2)
        cum2 = [0, 8, 21, 39, 62, 100]
        pts2 = [ax.c2p(20 * i, c) for i, c in enumerate(cum2)]
        lor2 = VMobject(color=C2, stroke_width=5).set_points_smoothly(pts2)
        A2 = Polygon(*[ax.c2p(0, 0), ax.c2p(100, 100)] + [lor2.point_from_proportion(1 - t) for t in np.linspace(0, 1, 60)],
                     stroke_width=0, fill_color=C3, fill_opacity=0.5)
        g2 = T("Gini falls ≈ 0.28", MID, C2).move_to(g[1], aligned_edge=LEFT)
        self.play(FadeOut(B), FadeOut(bl), FadeOut(dots), Transform(lor, lor2), Transform(A, A2), al.animate.move_to(ax.c2p(55, 45)),
                  Transform(g[1], g2), run_time=2)
        self.caption("Progressive taxes and transfers pull it toward equality.", color=C2, wait=1.6)
        self.ending("How far is the curve in your problem from the diagonal?")
