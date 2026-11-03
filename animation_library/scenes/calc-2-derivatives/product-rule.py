import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "product-rule",
    "title": "The product rule",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 2: Differentiation, definition and basic rules",
    "ced_topics": ["2.8"],
    "concept": "the product rule (fg)′ = f′g + fg′, seen as the change in area of a rectangle with sides f and g",
    "description": "A rectangle with sides f and g grows: one strip has area f′·g, the other f·g′, and the corner is negligible, giving (fg)′ = f′g + fg′. Ends with a worked example on x²·sin x.",
    "tags": ["product rule", "derivative", "product of functions", "differentiation rules", "multiply"],
    "aliases": ["derivative of a product", "first times derivative of second", "f g prime"],
    "example": "x² · sin x",
}


class ProductRule(BoardScene):
    def construct(self):
        self.title("The product rule")
        rect = Rectangle(width=3.6, height=2.4, color=C1, fill_opacity=0.25).shift(LEFT * 3 + DOWN * 0.3)
        lf = T("f", MID).next_to(rect, DOWN, buff=0.1)
        lg = T("g", MID).next_to(rect, LEFT, buff=0.1)
        area = T("f·g", BIG, C1).move_to(rect)
        self.play(Create(rect), Write(lf), Write(lg), Write(area))
        self.caption("Area = f · g. Now let both sides change a little.", wait=1)
        r = Rectangle(width=0.4, height=2.4, color=C3, fill_opacity=0.6).next_to(rect, RIGHT, buff=0)
        t = Rectangle(width=3.6, height=0.4, color=C2, fill_opacity=0.6).next_to(rect, UP, buff=0)
        c = Square(0.4, color=GREY_B, fill_opacity=0.3).next_to(r, UP, buff=0)
        lr = T("f′·g", SMALL, C3).next_to(r, RIGHT, buff=0.15)
        lt = T("f·g′", SMALL, C2).next_to(t, UP, buff=0.1)
        self.play(FadeIn(r), Write(lr))
        self.play(FadeIn(t), Write(lt))
        self.play(FadeIn(c))
        self.caption("New area: two strips. The tiny corner is too small to count.")
        rule = side_panel(T("(f·g)′ = f′·g + f·g′", BIG, HI), top=1.6, center_x=3.6)
        self.play(Write(rule))
        self.wait(1.5)
        ex = side_panel(T("(x² · sin x)′", MID), T("= 2x · sin x + x² · cos x", MID),
                        top=0.2, center_x=3.6)
        self.play(Write(ex[0]))
        self.play(Write(ex[1]))
        self.caption("first′ × second  +  first × second′", color=HI, wait=2.5)
        self.ending("Which two factors are in your product?")
