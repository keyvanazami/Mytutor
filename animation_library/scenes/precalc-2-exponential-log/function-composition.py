import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "function-composition",
    "title": "Composition of functions",
    "courses": ["AP Precalculus"],
    "unit": "Precalc 2: Exponential and logarithmic functions",
    "ced_topics": ["P 2.7"],
    "concept": "composition f(g(x)): the output of the inside function g becomes the input of the outside function f; order matters",
    "description": "Two function machines: x = 3 goes into g(x) = x + 1, its output 4 goes into f(x) = x², giving f(g(3)) = 16; swapping the order gives g(f(3)) = 10.",
    "tags": ["composition", "composite function", "function machine", "f of g of x", "inside function", "outside function", "order of composition"],
    "aliases": ["f(g(x))", "evaluate a composite function", "f circle g"],
    "example": "f(x) = x², g(x) = x + 1, x = 3",
}


class FunctionComposition(BoardScene):
    def construct(self):
        self.title("Composition: one machine feeds the next")
        def machine(label, color):
            box = RoundedRectangle(width=2.6, height=1.5, corner_radius=0.2, color=color, fill_opacity=0.2)
            return VGroup(box, T(label, MID, color).move_to(box))
        g = machine("g(x) = x + 1", C2).shift(LEFT * 2.2 + UP * 0.6)
        f = machine("f(x) = x²", C3).shift(RIGHT * 2.2 + UP * 0.6)
        a1 = Arrow(LEFT * 5.6 + UP * 0.6, g.get_left(), buff=0.1, color=GREY_B)
        a2 = Arrow(g.get_right(), f.get_left(), buff=0.1, color=GREY_B)
        a3 = Arrow(f.get_right(), RIGHT * 5.8 + UP * 0.6, buff=0.1, color=GREY_B)
        self.play(FadeIn(g), FadeIn(f), Create(a1), Create(a2), Create(a3))
        x = T("3", BIG, HI).next_to(a1.get_start(), UP)
        self.play(FadeIn(x))
        self.caption("f(g(3)): start inside. 3 goes into g first.")
        self.play(x.animate.move_to(g), run_time=1)
        x4 = T("4", BIG, HI).move_to(g).shift(UP * 1.1)
        self.play(ReplacementTransform(x, x4))
        self.caption("g gives 4, and that output is f's input.")
        self.play(x4.animate.move_to(f).shift(UP * 1.1), run_time=1)
        x16 = T("16", BIG, HI).next_to(a3.get_end(), UP)
        self.play(ReplacementTransform(x4, x16))
        res = T("f(g(3)) = f(4) = 16", MID, HI).shift(DOWN * 1.4)
        self.play(Write(res))
        self.caption("Other order: g(f(3)) = g(9) = 10. Order matters!", wait=2)
        res2 = T("g(f(3)) = g(9) = 10", MID, C2).next_to(res, DOWN, buff=0.3)
        self.play(Write(res2))
        self.caption("Work from the inside out.", color=HI, wait=2.5)
        self.ending("Which function is on the inside in yours?")
