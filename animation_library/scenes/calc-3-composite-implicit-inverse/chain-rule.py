import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "chain-rule",
    "title": "The chain rule as linked gears",
    "courses": ["AP Calculus AB", "AP Calculus BC"],
    "unit": "Calc 3: Composite, implicit and inverse functions",
    "ced_topics": ["3.1"],
    "concept": "the chain rule: the derivative of f(g(x)) is f′(g(x)) · g′(x), rates of change multiply through a chain",
    "description": "Three linked gears: x turns u = 3x three times as fast, u turns y = u² at rate 2u, so dy/dx = 2u · 3. Then the outside/inside pattern on (3x + 1)² and sin(x²).",
    "tags": ["chain rule", "composite function", "composition", "inside function", "outside function", "derivative", "nested function"],
    "aliases": ["derivative of the outside times derivative of the inside", "dy/du du/dx", "derivative of a function inside a function"],
    "example": "(3x + 1)², sin(x²)",
}


class ChainRule(BoardScene):
    def construct(self):
        self.title("The chain rule: rates multiply")
        def gear(r, color, label):
            teeth = VGroup(*[
                Rectangle(width=0.16, height=0.22, color=color, fill_opacity=1, stroke_width=0)
                .move_to([0, r + 0.08, 0]).rotate(a, about_point=ORIGIN)
                for a in np.linspace(0, TAU, int(r * 12), endpoint=False)
            ])
            body = Circle(radius=r, color=color, fill_opacity=0.25, stroke_width=4)
            spoke = Line(ORIGIN, [0, r * 0.8, 0], color=color, stroke_width=5)
            return VGroup(body, teeth, spoke, T(label, MID, color))
        gx = gear(0.55, C1, "x").shift(LEFT * 4.2 + UP * 0.4)
        gu = gear(1.0, C2, "u").shift(LEFT * 1.0 + UP * 0.4)
        gy = gear(0.7, C3, "y").shift(RIGHT * 2.3 + UP * 0.4)
        self.play(FadeIn(gx), FadeIn(gu), FadeIn(gy))
        self.caption("u = 3x + 1: u turns 3 times as fast as x.", wait=0.3)
        self.play(Rotate(gx[1:3], -TAU), Rotate(gu[1:3], TAU / 3), run_time=2)
        self.caption("y = u²: y changes 2u times as fast as u.", wait=0.3)
        self.play(Rotate(gu[1:3], TAU / 3), Rotate(gy[1:3], -TAU / 2), run_time=2)
        eq = T("dy/dx = (dy/du) · (du/dx) = 2u · 3", MID, HI).shift(DOWN * 1.6)
        self.play(Write(eq))
        self.caption("Chain the rates: multiply them.")
        self.clear_board()
        rule = T("( f(g(x)) )′ = f′(g(x)) · g′(x)", BIG, HI).shift(UP * 1.4)
        self.play(Write(rule))
        ex = VGroup(
            T("(3x + 1)²  →  2(3x + 1) · 3", MID),
            T("sin(x²)  →  cos(x²) · 2x", MID),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.4).next_to(rule, DOWN, buff=0.6)
        for e in ex:
            self.play(Write(e))
            self.wait(1)
        self.caption("Outside derivative (inside left alone) × inside derivative.", color=HI, wait=2.5)
        self.ending("What is the inside function in your problem?")
