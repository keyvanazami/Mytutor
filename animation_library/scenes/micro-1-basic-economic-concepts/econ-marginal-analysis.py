import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "econ-marginal-analysis",
    "title": "Marginal analysis: keep going while marginal benefit is at least marginal cost",
    "courses": ["AP Microeconomics", "AP Macroeconomics"],
    "unit": "Micro 1: Basic Economic Concepts",
    "ced_topics": ["1.5", "1.6"],
    "concept": "Rational decision makers compare the marginal benefit and marginal cost of one more unit; total net benefit is largest at the last unit where MB is still at least MC (MB = MC)",
    "description": "Five units with marginal benefit 10, 8, 6, 4, 2 dollars and marginal cost 2, 3, 5, 7, 9 dollars are drawn as paired bars: the gaps add +8, +5, +1 to net benefit, the fourth unit would subtract 3, so the best choice is 3 units with total net benefit 14 dollars.",
    "tags": ["marginal analysis", "marginal benefit", "marginal cost", "MB equals MC", "cost-benefit analysis", "net benefit", "optimal quantity", "rational choice", "think at the margin", "sunk cost"],
    "aliases": ["how many units should they choose", "what does MB = MC mean", "when should you stop doing more"],
    "example": "MB 10, 8, 6, 4, 2 vs MC 2, 3, 5, 7, 9 dollars: choose 3 units, net benefit 14",
}


class EconMarginalAnalysis(BoardScene):
    def construct(self):
        self.title("Think at the margin")
        ax, nums = board_axes((0, 6, 1), (0, 10, 2), x_len=6.2, y_len=4.4, x_label="unit", y_label="$", size=20)
        VGroup(ax, nums).shift(LEFT * 3.0 + DOWN * 0.2)
        mb, mc = [10, 8, 6, 4, 2], [2, 3, 5, 7, 9]
        self.play(Create(ax), FadeIn(nums), run_time=0.8)
        bmb = VGroup(*[hist_bars(ax, [i + 1 - 0.38], [v], 0.36, color=C1, opacity=0.8)[0] for i, v in enumerate(mb)])
        bmc = VGroup(*[hist_bars(ax, [i + 1 + 0.02], [v], 0.36, color=C3, opacity=0.8)[0] for i, v in enumerate(mc)])
        key = side_panel(T("■ marginal benefit", SMALL, C1), T("■ marginal cost", SMALL, C3), center_x=4.0, width=5.0)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bmb], lag_ratio=0.15), Write(key[0]), run_time=1.2)
        self.caption("Each extra unit is worth a bit less to you...", color=C1, wait=0.8)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bmc], lag_ratio=0.15), Write(key[1]), run_time=1.2)
        self.caption("...and costs a bit more to get.", color=C3, wait=0.8)

        lines = []
        for i in range(4):
            d = mb[i] - mc[i]
            lines.append(T(f"unit {i + 1}: {mb[i]} − {mc[i]} = {d:+d}", SMALL, C2 if d > 0 else C4))
        panel = side_panel(*key.copy(), *lines, center_x=4.0, width=5.0)
        self.play(ReplacementTransform(key, VGroup(*panel[:2])), run_time=0.3)
        for i in range(4):
            col = C2 if i < 3 else C4
            self.play(Write(panel[i + 2]), Indicate(VGroup(bmb[i], bmc[i]), color=col, scale_factor=1.08), run_time=0.8)
        self.caption("Do a unit only if MB is at least MC.", wait=1.2)
        cross = Cross(VGroup(bmb[3], bmc[3]), stroke_color=C4, stroke_width=5)
        best = SurroundingRectangle(VGroup(bmb[:3], bmc[:3]), color=C2, buff=0.1)
        tot = T("best: 3 units, net 8 + 5 + 1 = $14", SMALL, HI)
        panel2 = side_panel(*[m.copy() for m in panel], tot, center_x=4.0, width=5.0)
        self.play(Create(cross), Create(best), ReplacementTransform(panel, VGroup(*panel2[:6])), Write(tot))
        self.caption("Unit 4 would lose $3: stop where MB = MC.", color=HI, wait=1.8)
        self.ending("Compare MB and MC for the next unit in your problem.")
