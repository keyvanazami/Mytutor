import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "em-gauss-law-shell",
    "title": "Gauss's law: field inside and outside a charged spherical shell",
    "courses": ["AP Physics C: Electricity and Magnetism"],
    "unit": "EM 8: Electric Charges, Fields, and Gauss's Law",
    "ced_topics": ["8.5", "8.6"],
    "concept": "Gauss's law, ∮E·dA = Q_enc/ε₀, with a symmetric Gaussian surface gives the field: zero inside a charged shell (no enclosed charge) and kQ/r² outside",
    "description": "A spherical Gaussian surface grows from the center of a charged shell of radius R: while it is inside, it encloses no charge and the E(r) graph stays at zero; once it passes the shell it encloses Q, radial field arrows appear on it and shrink as it grows, and the graph jumps to kQ/R² and falls as 1/r², from E·4πr² = Q/ε₀.",
    "tags": ["Gauss's law", "Gaussian surface", "electric flux", "enclosed charge", "spherical shell", "field inside a shell is zero", "E = kQ/r^2 outside", "E versus r graph", "spherical symmetry"],
    "aliases": ["why is the field inside a charged shell zero", "how do I use Gauss's law for a sphere", "what Gaussian surface should I pick"],
    "example": "thin spherical shell of radius R with charge +Q; Gaussian sphere of radius r from 0 to about 2R",
}


class EmGaussLawShell(BoardScene):
    def construct(self):
        self.title("Gauss's law: a charged shell")
        C = np.array([-3.6, 0.1, 0])
        Rs = 1.15
        shell = Circle(radius=Rs, color=C3, stroke_width=6).move_to(C)
        charges = VGroup(*[T("+", 24, C3).move_to(C + (Rs + 0.22) * np.array([np.cos(a), np.sin(a), 0]))
                           for a in np.linspace(0, TAU, 12, endpoint=False)])
        qlab = T("Q on shell", SMALL, C3).move_to(C + DOWN * 2.6)
        self.play(Create(shell), FadeIn(charges), Write(qlab), run_time=1.2)

        ax, ex = board_axes((0, 2.6, 1), (0, 1.2, 1), x_len=5.0, y_len=2.8, numbers=False, x_label="r", y_label="E", size=22)
        VGroup(ax, ex).move_to([3.4, -1.05, 0])
        rtick = T("R", SMALL, C3).next_to(ax.c2p(1, 0), DOWN, buff=0.12)
        self.play(Create(ax), FadeIn(ex), Write(rtick), run_time=0.8)
        law = T("∮ E·dA = Qenc / ε₀", SMALL, HI).move_to([3.4, 2.3, 0])
        self.play(Write(law))

        rt = ValueTracker(0.25)
        gs = always_redraw(lambda: DashedVMobject(Circle(radius=Rs * rt.get_value(), color=C2, stroke_width=3).move_to(C), num_dashes=30))

        def curve():
            t = rt.get_value()
            g = VGroup(Line(ax.c2p(0, 0), ax.c2p(min(t, 1), 0), color=C2, stroke_width=6))
            if t > 1.02:
                g.add(DashedLine(ax.c2p(1, 0), ax.c2p(1, 1), color=GREY_A, stroke_width=2))
                g.add(ax.plot(lambda x: 1 / x ** 2, x_range=[1, t], color=C2, stroke_width=6))
            return g

        def arrows():
            t = rt.get_value()
            g = VGroup()
            if t > 1.02:
                L = 1.5 / t ** 2
                for a in np.linspace(0, TAU, 8, endpoint=False):
                    u = np.array([np.cos(a), np.sin(a), 0])
                    p = C + u * Rs * t
                    g.add(Arrow(p, p + u * L, buff=0, color=C1, stroke_width=5, max_tip_length_to_length_ratio=0.35))
            return g

        tr = always_redraw(curve)
        ar = always_redraw(arrows)
        self.add(gs, tr, ar)
        self.caption("Grow a Gaussian sphere of radius r.", color=C2, wait=0.6)
        self.play(rt.animate.set_value(0.95), run_time=2.0)
        inside = T("Qenc = 0  →  E = 0", SMALL, C2).move_to([3.4, 1.65, 0])
        self.play(Write(inside))
        self.caption("Inside the shell: no charge enclosed, so E = 0.", wait=1.3)
        self.play(rt.animate.set_value(2.1), run_time=3.0, rate_func=linear)
        out1 = T("E · 4πr² = Q / ε₀", SMALL, C1).move_to([3.4, 1.65, 0])
        out2 = T("E = kQ / r²", SMALL, HI).move_to([3.4, 1.05, 0])
        self.play(ReplacementTransform(inside, out1), Write(out2))
        self.caption("Outside: it encloses Q, and E falls as 1 / r².", color=C1, wait=1.5)
        self.caption("Symmetry makes E the same all over the sphere.", wait=1.6)
        self.ending("What Gaussian surface matches the symmetry in yours?")
