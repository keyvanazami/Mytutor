import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-mrp-hiring",
    "title": "Hiring labor: marginal revenue product = marginal resource cost",
    "courses": ["AP Microeconomics"],
    "unit": "Micro 5: Factor Markets",
    "ced_topics": ["5.1", "5.2", "5.3"],
    "concept": "A firm hires workers until the marginal revenue product (MRP = marginal product × marginal revenue, or × price for a competitive seller) equals the marginal resource cost, which is the market wage in a competitive labor market; MRP is the firm's labor demand, so a higher product price or productivity shifts it right",
    "description": "Workers 1 to 5 add 10, 8, 6, 4, 2 units of output that sell for 5 dollars each, so MRP bars of 50, 40, 30, 20, 10 dollars rise; a horizontal wage line at 25 dollars (MRC) shows the first 3 workers are worth hiring and the 4th is not; then the product price doubles to 10 dollars, every bar doubles and the firm now hires 4 at the same wage.",
    "tags": ["marginal revenue product", "MRP", "marginal resource cost", "MRC", "MRP = MRC", "derived demand", "labor demand", "how many workers to hire", "marginal product of labor", "factor demand shift"],
    "aliases": ["how many workers should the firm hire", "how to calculate MRP", "what shifts labor demand"],
    "example": "MP 10, 8, 6, 4, 2; P = 5 dollars → MRP 50, 40, 30, 20, 10; wage 25 dollars → hire 3",
}


class EconMrpHiring(BoardScene):
    def construct(self):
        self.title("How many workers to hire?")
        ax, nums = board_axes((0, 6, 1), (0, 100, 20), x_len=6.0, y_len=4.4, x_label="worker", y_label="$", size=20)
        VGroup(ax, nums).shift(LEFT * 3.0 + DOWN * 0.25)
        self.play(Create(ax), FadeIn(nums), run_time=0.8)
        mp = [10, 8, 6, 4, 2]
        p = side_panel(T("MRP = MP × P", MID, C1), T("MP: 10, 8, 6, 4, 2", SMALL), T("P = $5 per unit", SMALL),
                       T("wage = MRC = $25", SMALL, C3), T("hire 3 workers", MID, HI), center_x=4.0, width=5.2)
        self.play(Write(p[:3]))
        bars = VGroup(*[hist_bars(ax, [i + 1 - 0.3], [m * 5], 0.6, color=C1, opacity=0.75)[0] for i, m in enumerate(mp)])
        vals = VGroup(*[T(str(m * 5), 22, C1).next_to(b, UP, buff=0.06) for m, b in zip(mp, bars)])
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.15), FadeIn(vals), run_time=1.5)
        self.caption("Each worker's MRP: extra output times its price.", color=C1, wait=1.0)
        w = Line(ax.c2p(0, 25), ax.c2p(5.8, 25), color=C3, stroke_width=5)
        wl = T("MRC", 22, C3).next_to(w, RIGHT, buff=0.1)
        self.play(Create(w), FadeIn(wl), Write(p[3]))
        self.caption("Competitive labor market: each worker costs the wage.", color=C3, wait=1.0)
        for i in range(3):
            self.play(Indicate(bars[i], color=C2), run_time=0.45)
        cross = Cross(bars[3], stroke_color=C4, stroke_width=5)
        self.play(Create(cross))
        self.play(Write(p[4]))
        self.caption("Hire while MRP ≥ MRC: worker 4 adds only $20.", color=HI, wait=1.3)

        bars2 = VGroup(*[hist_bars(ax, [i + 1 - 0.3], [m * 10], 0.6, color=C2, opacity=0.75)[0] for i, m in enumerate(mp)])
        vals2 = VGroup(*[T(str(m * 10), 22, C2).next_to(b, UP, buff=0.06) for m, b in zip(mp, bars2)])
        np2 = T("P rises to $10", SMALL, C2).move_to(p[2], aligned_edge=LEFT)
        nh = T("hire 4 workers", MID, HI).move_to(p[4], aligned_edge=LEFT)
        self.play(FadeOut(cross), ReplacementTransform(bars, bars2), ReplacementTransform(vals, vals2),
                  ReplacementTransform(p[2], np2), ReplacementTransform(p[4], nh), run_time=1.6)
        self.caption("Product price doubles: MRP (labor demand) shifts up.", color=C2, wait=1.0)
        self.play(Indicate(bars2[3], color=HI))
        self.caption("Now worker 4 is worth $40 > $25: hire 4.", color=HI, wait=1.5)
        self.ending("Compare each worker's MRP with the MRC in your problem.")
