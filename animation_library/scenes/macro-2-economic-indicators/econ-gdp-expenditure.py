import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-gdp-expenditure",
    "title": "GDP by the expenditure approach: C + I + G + Xn",
    "courses": ["AP Macroeconomics"],
    "unit": "Macro 2: Economic Indicators and the Business Cycle",
    "ced_topics": ["2.1", "2.2"],
    "concept": "GDP is the market value of all final goods and services produced within a country in a year; by the expenditure approach it is consumption + gross private investment + government purchases + net exports (exports − imports), and it leaves out intermediate goods, used goods, financial transactions and transfer payments",
    "description": "Bars for consumption 14, investment 4, government purchases 4 (trillion dollars) stack into one GDP bar, then net exports of −1 (exports 3 minus imports 4) pull the top down to GDP = 21 trillion; four items (a used car, shares of stock, a Social Security check, steel bought to make cars) fly toward the bar and are crossed out as not counted.",
    "tags": ["GDP", "gross domestic product", "expenditure approach", "C + I + G + Xn", "net exports", "consumption investment government", "what counts in GDP", "transfer payments not in GDP", "intermediate goods", "final goods and services"],
    "aliases": ["how to calculate GDP", "what is not counted in GDP", "why are imports subtracted from GDP"],
    "example": "C 14, I 4, G 4, X 3, M 4 (trillion dollars): GDP = 21 trillion",
}


class EconGdpExpenditure(BoardScene):
    def construct(self):
        self.title("GDP = C + I + G + Xn")
        base = np.array([-4.6, -2.4, 0])
        unit = 0.2
        parts = [("C", 14, C1), ("I", 4, C2), ("G", 4, C3)]
        singles = VGroup()
        for i, (name, v, col) in enumerate(parts):
            r = Rectangle(width=0.9, height=v * unit, stroke_width=2, stroke_color=BOARD, fill_color=col, fill_opacity=0.8)
            r.move_to(base + np.array([i * 1.3, v * unit / 2, 0]))
            lab = T(f"{name} = {v}", 22, col).next_to(r, UP, buff=0.08)
            singles.add(VGroup(r, lab))
        floor = Line([-5.3, -2.4, 0], [1.6, -2.4, 0], color=GREY_B, stroke_width=2)
        self.play(Create(floor))
        self.play(LaggedStart(*[GrowFromEdge(s[0], DOWN) for s in singles], lag_ratio=0.2), FadeIn(VGroup(*[s[1] for s in singles])), run_time=1.5)
        self.caption("Spending on final goods, in trillions of dollars.", wait=0.8)
        names = side_panel(T("C  consumption", SMALL, C1), T("I  investment (new capital)", SMALL, C2),
                           T("G  government purchases", SMALL, C3), T("Xn  exports − imports", SMALL, C4),
                           center_x=4.4, width=4.6)
        self.play(Write(names))

        sx = -0.6
        stack, y = VGroup(), -2.4
        for (name, v, col) in parts:
            r = Rectangle(width=1.2, height=v * unit, stroke_width=2, stroke_color=BOARD, fill_color=col, fill_opacity=0.8)
            r.move_to([sx, y + v * unit / 2, 0])
            stack.add(r)
            y += v * unit
        self.play(*[ReplacementTransform(singles[i][0].copy(), stack[i]) for i in range(3)], run_time=1.5)
        self.play(FadeOut(singles))
        self.caption("Stack them up: 14 + 4 + 4 = 22...", wait=0.8)
        xn = Rectangle(width=1.2, height=1 * unit, stroke_color=C4, stroke_width=3, fill_color=C4, fill_opacity=0.5)
        xn.move_to([sx + 1.4, y - unit / 2, 0])
        xnl = T("Xn = 3 − 4 = −1", 22, C4).next_to(xn, RIGHT, buff=0.15)
        self.play(FadeIn(xn), Write(xnl))
        cut = Rectangle(width=1.2, height=unit, stroke_width=0, fill_color=BOARD, fill_opacity=1).move_to([sx, y - unit / 2, 0])
        self.play(xn.animate.move_to(cut), FadeIn(cut), run_time=1)
        self.play(FadeOut(xn), FadeOut(xnl))
        tot = T("GDP = 21", MID, HI).next_to(stack, UP, buff=0.3)
        self.play(Write(tot))
        self.caption("...minus imports made abroad: GDP = 21 trillion.", color=HI, wait=1.0)

        out = [T("used car", SMALL), T("shares of stock", SMALL), T("Social Security check", SMALL), T("steel for new cars", SMALL)]
        why = [T("not new production", 22, GREY_A), T("financial asset", 22, GREY_A), T("transfer payment", 22, GREY_A), T("intermediate good", 22, GREY_A)]
        col = VGroup(*[VGroup(o, w).arrange(DOWN, buff=0.06, aligned_edge=LEFT) for o, w in zip(out, why)]).arrange(DOWN, buff=0.3, aligned_edge=LEFT)
        col.move_to([-3.9, -0.1, 0])
        self.play(FadeOut(names), LaggedStart(*[FadeIn(c, shift=RIGHT) for c in col], lag_ratio=0.2), run_time=1.4)
        crosses = VGroup(*[Cross(c[0], stroke_color=C4, stroke_width=4) for c in col])
        self.play(LaggedStart(*[Create(x) for x in crosses], lag_ratio=0.15))
        self.caption("Not counted: used, financial, transfers, intermediate.", color=C4, wait=1.6)
        self.ending("Is the item in your problem a new final good or service?")
