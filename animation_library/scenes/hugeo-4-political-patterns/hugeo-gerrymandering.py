import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-gerrymandering",
    "title": "Redistricting and gerrymandering: packing and cracking",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 4: Political Patterns and Processes",
    "ced_topics": ["4.6"],
    "concept": "How district boundaries are drawn can change who wins even when the votes stay the same; gerrymandering uses packing (concentrating the other side's voters into a few districts) and cracking (splitting them across many districts so they are a minority everywhere)",
    "description": "Fifty voters sit in a 10-by-5 grid: 30 for Party A (purple) and 20 for Party B (orange), split into 5 districts of 10. Drawing districts as vertical strips gives A 3 seats and B 2 (proportional). Redrawing them as horizontal rows cracks B's voters (each row is 6 A to 4 B) so A wins all 5. A third map packs A's voters into two districts that are 100% A, and B wins the other three, 3 seats to 2, with fewer votes.",
    "tags": ["gerrymandering", "packing and cracking", "redistricting", "reapportionment", "electoral districts", "internal boundaries", "majority-minority district", "voting districts", "political geography", "Baker v. Carr"],
    "aliases": ["what is packing and cracking", "how does gerrymandering work", "how can a party win more seats with fewer votes"],
    "example": "50 voters (30 A, 20 B), 5 districts of 10: 3-2, 5-0 and 2-3 outcomes",
}

COLS, ROWS, S = 10, 5, 0.62


class HugeoGerrymandering(BoardScene):
    def construct(self):
        self.title("Packing and cracking")
        ox, oy = -3.1, -0.05

        def pos(c, r):
            return np.array([ox + (c - 4.5) * S, oy + (2 - r) * S, 0])
        PA, PB = PURPLE_B, C3
        dots = VGroup(*[Dot(pos(c, r), radius=0.16, color=PA if c < 6 else PB) for r in range(ROWS) for c in range(COLS)])
        key = VGroup(VGroup(Dot(color=PA, radius=0.14), T("Party A: 30 voters", 24, PA)).arrange(RIGHT, buff=0.15),
                     VGroup(Dot(color=PB, radius=0.14), T("Party B: 20 voters", 24, PB)).arrange(RIGHT, buff=0.15))
        key.arrange(DOWN, aligned_edge=LEFT, buff=0.15).move_to([4.2, 2.2, 0])
        self.play(LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.01), FadeIn(key), run_time=1.2)
        self.caption("50 voters, 5 districts of 10 each.", wait=0.6)

        def borders(assign):
            """Lines on cell edges where neighbouring cells sit in different districts, plus the outer frame."""
            g = VGroup()
            for r in range(ROWS):
                for c in range(COLS):
                    p = pos(c, r)
                    if c + 1 < COLS and assign[r][c] != assign[r][c + 1]:
                        g.add(Line(p + np.array([S / 2, S / 2, 0]), p + np.array([S / 2, -S / 2, 0]), color=CHALK, stroke_width=5))
                    if r + 1 < ROWS and assign[r][c] != assign[r + 1][c]:
                        g.add(Line(p + np.array([-S / 2, -S / 2, 0]), p + np.array([S / 2, -S / 2, 0]), color=CHALK, stroke_width=5))
            g.add(Rectangle(width=COLS * S, height=ROWS * S, color=CHALK, stroke_width=5).move_to([ox, oy, 0]))
            return g

        def winners(assign):
            res = {}
            for r in range(ROWS):
                for c in range(COLS):
                    res.setdefault(assign[r][c], []).append(c < 6)
            a = sum(1 for v in res.values() if sum(v) > len(v) / 2)
            return a, len(res) - a

        def tally(assign, label):
            a, b = winners(assign)
            t = VGroup(T(label, SMALL, HI), T(f"A wins {a}   B wins {b}", MID, CHALK))
            t.arrange(DOWN, aligned_edge=LEFT, buff=0.15).move_to([4.2, 0.2, 0])
            return t
        strips = [[c // 2 for c in range(COLS)] for _ in range(ROWS)]
        rows = [[r for _ in range(COLS)] for r in range(ROWS)]
        pack = [[0] * COLS for _ in range(ROWS)]
        for r in range(ROWS):
            for c in range(COLS):
                if c < 2:
                    pack[r][c] = 0
                elif c < 4:
                    pack[r][c] = 1
                elif c == 9 or r == 2:
                    pack[r][c] = 3
                elif r < 2:
                    pack[r][c] = 2
                else:
                    pack[r][c] = 4
        maps = [(strips, "Map 1: strips", "Strips: 3 seats to 2, close to the vote share.", CHALK),
                (rows, "Map 2: crack B", "Cracking: B is outvoted 6 to 4 in every district.", PA),
                (pack, "Map 3: pack A", "Packing: A crammed into 2 districts, so B wins 3.", PB)]
        cur_b, cur_t = None, None
        for assign, label, cap, col in maps:
            b, t = borders(assign), tally(assign, label)
            if cur_b is None:
                self.play(Create(b), FadeIn(t), run_time=1.2)
            else:
                self.play(ReplacementTransform(cur_b, b), ReplacementTransform(cur_t, t), run_time=1.2)
            cur_b, cur_t = b, t
            self.caption(cap, color=col, wait=1.4)
        note = VGroup(T("Same votes, different lines,", SMALL, HI), T("different winners.", SMALL, HI)).arrange(DOWN, buff=0.1)
        note.move_to([4.2, -1.4, 0])
        self.play(FadeIn(note))
        self.caption("Whoever draws the lines can shape the result.", color=HI, wait=1.2)
        self.ending("Is your district map packing or cracking?")
