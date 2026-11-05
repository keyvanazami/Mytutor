import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "mech-impulse-area",
    "title": "Impulse is the area under the force-time graph",
    "courses": ["AP Physics 1", "AP Physics C: Mechanics"],
    "unit": "Mech 4: Linear Momentum",
    "ced_topics": ["4.2"],
    "concept": "Impulse J = F̄Δt is the area under a force-time graph and equals the change in momentum; spreading the same impulse over a longer time lowers the peak force",
    "description": "A kick pushes on a 0.2 kg ball with a force that rises to 400 N and falls back over 20 ms. The area under the F-t triangle fills (½ × 0.020 × 400 = 4 N·s) while the ball's velocity arrow grows to Δp/m = 20 m/s. Then a second, flatter triangle lasting 80 ms with a 100 N peak fills the same area: same impulse and same final speed, a quarter of the peak force, the idea behind airbags and bending your knees.",
    "tags": ["impulse", "area under force time graph", "change in momentum", "impulse-momentum theorem", "J = FΔt", "average force", "collision time", "airbag", "momentum p = mv", "force time graph"],
    "aliases": ["how do I find impulse from a graph", "why do airbags reduce force", "what is the impulse momentum theorem"],
    "example": "0.2 kg ball, triangle 400 N peak over 0.020 s: J = 4 N·s, v = 20 m/s; same J over 0.080 s needs only a 100 N peak",
}


class MechImpulseArea(BoardScene):
    def construct(self):
        self.title("Impulse = area under F-t")
        ax, ex = board_axes((0, 100, 20), (0, 400, 100), x_len=6.6, y_len=4.0, x_label="t (ms)", y_label="F (N)", size=20)
        VGroup(ax, ex).move_to([-2.6, -0.2, 0])
        self.play(Create(ax), FadeIn(ex), run_time=0.8)

        def tri(T_ms, peak):
            return lambda t: peak * (1 - abs(2 * t / T_ms - 1)) if 0 <= t <= T_ms else 0

        f1 = tri(20, 400)
        g1 = ax.plot(f1, x_range=[0, 20, 0.25], color=C3, stroke_width=4, use_smoothing=False)
        ball = Circle(radius=0.3, color=CHALK, stroke_width=3).set_fill(GREY_B, 0.4).move_to([3.6, 1.6, 0])
        bl = T("0.2 kg", 22, GREY_A).next_to(ball, DOWN, buff=0.1)
        self.play(Create(g1), FadeIn(ball), FadeIn(bl))
        self.caption("A kick: the force rises and falls in 20 ms.", wait=0.8)
        tk = ValueTracker(0.01)
        area = always_redraw(lambda: ax.get_area(g1, x_range=[0, tk.get_value()], color=C3, opacity=0.45))
        J = lambda t: 0.2 * 2 * (t / 20) ** 2 * 400 * 0.01 / 2 if t <= 10 else 4 - 0.2 * 2 * ((20 - t) / 20) ** 2 * 400 * 0.01 / 2
        varrow = always_redraw(lambda: vec(ball.get_right() + RIGHT * 0.05,
                                           ball.get_right() + RIGHT * (0.06 + 0.1 * J(tk.get_value()) / 0.2 / 1.0 * 0.85), C2, stroke_width=6))
        vt = always_redraw(lambda: T(f"v = {J(tk.get_value()) / 0.2:.0f} m/s", SMALL, C2).move_to([4.3, 0.7, 0]))
        self.add(area, varrow, vt)
        self.play(tk.animate.set_value(20), run_time=2.2, rate_func=linear)
        a1 = T("½ (0.020)(400) = 4 N·s", SMALL, C3).move_to(ax.c2p(52, 360))
        self.play(Write(a1))
        self.caption("Area = impulse = Δp = 4 N·s, so v = 20 m/s.", wait=1.6)
        f2 = tri(80, 100)
        g2 = ax.plot(f2, x_range=[0, 80, 0.5], color=C1, stroke_width=4, use_smoothing=False)
        ar2 = ax.get_area(g2, x_range=[0, 80], color=C1, opacity=0.45)
        self.play(Create(g2), run_time=1.0)
        self.play(FadeIn(ar2), run_time=1.0)
        a2 = T("½ (0.080)(100) = 4 N·s", SMALL, C1).move_to(ax.c2p(70, 160))
        self.play(Write(a2))
        self.caption("Same area over 80 ms: peak only 100 N.", wait=1.6)
        panel = side_panel(T("J = Δp = F̄ Δt", SMALL, HI), T("longer Δt →", SMALL), T("smaller force", SMALL),
                           center_x=4.4, width=3.6, top=-0.3, buff=0.2)
        self.play(Write(panel))
        self.caption("Longer contact time, smaller force: airbags.", wait=1.6)
        self.ending("Can you find the area under your force graph?")
