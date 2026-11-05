import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csp-packets-fault-tolerance",
    "title": "Packets, routing and fault tolerance",
    "courses": ["AP Computer Science Principles"],
    "unit": "CSP 4: Computer Systems and Networks",
    "ced_topics": ["4.1", "4.2"],
    "concept": "Data sent over the Internet is broken into packets that may take different routes and arrive out of order; redundant paths let packets be rerouted around a failed connection, which makes the network fault tolerant",
    "description": "A message from A to B is split into 4 numbered packets that travel through a mesh of routers by different paths; one connection fails with a red cross and the next packet is rerouted around it; the packets reach B in the order 2, 1, 4, 3 and are put back in order 1, 2, 3, 4 using their numbers.",
    "tags": ["packets", "routing", "fault tolerance", "redundancy", "Internet", "packet switching", "out of order packets", "router", "failed connection", "TCP IP"],
    "aliases": ["why is the Internet fault tolerant", "do packets take the same path", "what happens when a connection fails"],
    "example": "4 packets from A to B over 5 routers; link R3–R4 fails",
}


class CspPacketsFaultTolerance(BoardScene):
    def construct(self):
        self.title("Packets and fault tolerance")
        P = {"A": [-5.9, 0.3, 0], "R1": [-3.0, 1.9, 0], "R2": [-3.0, -1.3, 0], "R3": [0, 0.3, 0],
             "R4": [3.0, 1.9, 0], "R5": [3.0, -1.3, 0], "B": [5.9, 0.3, 0]}
        edges = [("A", "R1"), ("A", "R2"), ("R1", "R3"), ("R2", "R3"), ("R1", "R4"), ("R2", "R5"), ("R3", "R4"),
                 ("R3", "R5"), ("R4", "B"), ("R5", "B")]
        lines = {}
        for a, b in edges:
            lines[(a, b)] = Line(P[a], P[b], color=GREY_B, stroke_width=3)
        nodes = {}
        for k, p in P.items():
            col = HI if k in ("A", "B") else C1
            r = 0.42 if k in ("A", "B") else 0.36
            c = Circle(radius=r, color=col, stroke_width=3).set_fill(BOARD, 1).move_to(p)
            nodes[k] = VGroup(c, T(k, SMALL if len(k) > 1 else MID, col).move_to(p))
        self.play(*[Create(l) for l in lines.values()], run_time=0.8)
        self.play(*[FadeIn(n) for n in nodes.values()], run_time=0.5)

        def pk(i):
            sq = Square(0.5, stroke_color=C3, stroke_width=2, fill_color=C3, fill_opacity=0.85)
            return VGroup(sq, T(str(i), 28, BOARD).move_to(sq))
        pks = [pk(i) for i in range(1, 5)]
        for i, p in enumerate(pks):
            p.move_to(np.array(P["A"]) + LEFT * 0 + DOWN * 0.95 + RIGHT * (i - 1.5) * 0.56)
        self.play(LaggedStart(*[FadeIn(p, scale=0.5) for p in pks], lag_ratio=0.15), run_time=0.8)
        self.caption("The message is split into numbered packets.", wait=0.6)

        def route(p, names, rt=0.45):
            for nm in names:
                self.play(p.animate.move_to(P[nm]), run_time=rt)

        routes = {2: ["A", "R1", "R4", "B"], 1: ["A", "R2", "R3", "R4", "B"]}
        self.play(pks[1].animate.move_to(P["A"]), run_time=0.3)
        route(pks[1], routes[2][1:], 0.4)
        self.play(pks[1].animate.move_to([4.4, -2.3, 0]), run_time=0.3)
        self.play(pks[0].animate.move_to(P["A"]), run_time=0.3)
        route(pks[0], ["R2", "R3", "R4", "B"], 0.35)
        self.play(pks[0].animate.move_to([5.0, -2.3, 0]), run_time=0.3)
        self.caption("Packets can take different routes.", wait=0.5)

        bad = lines[("R3", "R4")]
        x = Cross(stroke_color=RED, stroke_width=8).scale(0.3).move_to(bad.get_center())
        self.play(bad.animate.set_color(RED).set_opacity(0.5), Create(x), run_time=0.6)
        self.caption("A connection fails...", wait=0.3)
        self.play(pks[3].animate.move_to(P["A"]), run_time=0.3)
        route(pks[3], ["R2", "R3"], 0.35)
        self.play(Indicate(nodes["R3"], color=C2), run_time=0.4)
        route(pks[3], ["R5", "B"], 0.35)
        self.play(pks[3].animate.move_to([5.6, -2.3, 0]), run_time=0.3)
        self.caption("...so packets are rerouted around it.", wait=0.4)
        self.play(pks[2].animate.move_to(P["A"]), run_time=0.3)
        route(pks[2], ["R1", "R3", "R5", "B"], 0.3)
        self.play(pks[2].animate.move_to([6.2, -2.3, 0]), run_time=0.3)
        arrive = T("arrived: 2 1 4 3", SMALL, GREY_A).next_to(VGroup(*pks), LEFT, buff=0.3)
        self.play(FadeIn(arrive), run_time=0.3)
        order = [pks[0], pks[1], pks[2], pks[3]]
        self.play(*[p.animate.move_to([4.4 + 0.6 * i, -2.3, 0]) for i, p in enumerate(order)],
                  Transform(arrive, T("put in order: 1 2 3 4", SMALL, C2).next_to([4.1, -2.3, 0], LEFT, buff=0.3)),
                  run_time=0.8)
        self.caption("Numbers let B put the packets back in order.", wait=1.0)
        self.caption("Extra paths (redundancy) make it fault tolerant.", wait=1.4)
        self.ending("If one connection fails in your network, is there another path?")
