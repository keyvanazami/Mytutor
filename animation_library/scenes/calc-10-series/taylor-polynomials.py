import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403
import math  # noqa: E402

META = {
    "id": "taylor-polynomials",
    "title": "Taylor polynomials",
    "courses": ["AP Calculus BC"],
    "unit": "Calc 10: Infinite sequences and series",
    "ced_topics": ["10.11", "10.13", "10.14", "10.15"],
    "concept": "Taylor and Maclaurin polynomials match a function's value and derivatives at a point; adding terms f⁽ⁿ⁾(a)(x − a)ⁿ/n! hugs the curve further out; Maclaurin series of sin x, cos x, eˣ",
    "description": "Polynomials of degree 1, 3, 5, 7 and 9 for sin x are drawn one after another, each matching more derivatives at 0 and following the sine curve over a wider stretch.",
    "tags": ["Taylor polynomial", "Maclaurin polynomial", "Taylor series", "Maclaurin series", "approximation", "power series", "derivatives at a point", "factorial", "sin x series"],
    "aliases": ["write the Taylor polynomial", "third degree Taylor polynomial", "series for sin x"],
    "example": "sin x at 0: x − x³/3! + x⁵/5! − …",
}


class TaylorPolynomials(BoardScene):
    def construct(self):
        self.title("Taylor polynomials")
        ax = Axes(x_range=[-7, 7, 1], y_range=[-2.2, 2.2, 1], x_length=11, y_length=3.8,
                  axis_config={"color": GREY_B, "include_tip": False}).shift(DOWN * 0.1)
        s = ax.plot(np.sin, x_range=[-7, 7], color=C1, stroke_width=5)
        self.play(Create(ax), Create(s), run_time=1.5)
        self.caption("Build a polynomial that matches sin x at 0, derivative by derivative.", wait=1)
        def P(x, deg):
            return sum((-1) ** k * x ** (2 * k + 1) / math.factorial(2 * k + 1) for k in range(deg // 2 + 1))
        labels = {1: "x", 3: "x − x³/3!", 5: "… + x⁵/5!", 7: "… − x⁷/7!", 9: "… + x⁹/9!"}
        cur = None
        lab = None
        for deg in (1, 3, 5, 7, 9):
            xs = [x for x in np.linspace(-7, 7, 1401) if abs(P(x, deg)) <= 2.2]
            pg = ax.plot(lambda x, d=deg: P(x, d), x_range=[xs[0], xs[-1]], color=C3, stroke_width=3)
            nl = T(f"degree {deg}:  {labels[deg]}", MID, C3).to_edge(DOWN, buff=1.2)
            if cur is None:
                self.play(Create(pg), Write(nl))
            else:
                self.play(ReplacementTransform(cur, pg), ReplacementTransform(lab, nl))
            cur, lab = pg, nl
            self.wait(1.2)
        self.caption("Each new term hugs the curve over a wider stretch.")
        self.caption("Term n: f⁽ⁿ⁾(a) (x − a)ⁿ / n!", color=HI, wait=2.5)
        self.ending("What are the derivatives of yours at the center?")
