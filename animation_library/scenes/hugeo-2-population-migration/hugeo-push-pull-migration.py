import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-push-pull-migration",
    "title": "Push and pull factors, intervening obstacles and opportunities",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 2: Population and Migration Patterns and Processes",
    "ced_topics": ["2.10", "2.11"],
    "concept": "Migration is driven by push factors at the origin and pull factors at the destination (economic, social, political, environmental); intervening obstacles can stop migrants and intervening opportunities can make them settle before reaching the planned destination",
    "description": "An origin and a destination are drawn on either side of the board. Push factors (few jobs, drought, conflict) appear as arrows pushing out of the origin, pull factors (jobs, safety, family already there) as arrows pulling toward the destination. Migrant dots start to travel: a wall labelled intervening obstacle (border controls, cost) stops some, a town in between labelled intervening opportunity (jobs found on the way) keeps others, and the rest arrive. Factors are tagged economic, environmental or political.",
    "tags": ["push and pull factors", "migration", "Ravenstein's laws", "intervening obstacles", "intervening opportunity", "economic migrant", "refugee", "voluntary migration", "forced migration", "chain migration"],
    "aliases": ["what are push and pull factors", "what is an intervening opportunity", "why do people migrate"],
    "example": "origin with few jobs, drought, conflict; destination with jobs, safety, family; a border obstacle and a town on the way",
}


class HugeoPushPullMigration(BoardScene):
    def construct(self):
        self.title("Push and pull factors")
        origin = Circle(radius=1.0, color=C3, stroke_width=4).set_fill(C3, 0.2).move_to([-4.9, 0.3, 0])
        dest = Circle(radius=1.0, color=C2, stroke_width=4).set_fill(C2, 0.2).move_to([4.9, 0.3, 0])
        ol = T("origin", SMALL, C3).next_to(origin, DOWN, buff=0.12)
        dl = T("destination", SMALL, C2).next_to(dest, DOWN, buff=0.12)
        self.play(FadeIn(origin), FadeIn(dest), FadeIn(ol), FadeIn(dl), run_time=0.8)
        pushes = VGroup(T("few jobs (economic)", 22, C3), T("drought (environmental)", 22, C3),
                        T("conflict (political)", 22, C3)).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        pushes.move_to([-4.6, 2.35, 0])
        pulls = VGroup(T("jobs, higher wages", 22, C2), T("safety", 22, C2),
                       T("family already there", 22, C2)).arrange(DOWN, aligned_edge=RIGHT, buff=0.12)
        pulls.move_to([4.6, 2.35, 0])
        pa = Arrow(origin.get_right(), origin.get_right() + RIGHT * 1.4, buff=0.05, color=C3, stroke_width=7)
        pla = Arrow(dest.get_left() + LEFT * 1.4, dest.get_left(), buff=0.05, color=C2, stroke_width=7)
        pt = T("push", SMALL, C3).next_to(pa, DOWN, buff=0.08)
        plt = T("pull", SMALL, C2).next_to(pla, DOWN, buff=0.08)
        self.play(LaggedStart(*[FadeIn(p) for p in pushes], lag_ratio=0.3), GrowArrow(pa), FadeIn(pt), run_time=1.2)
        self.caption("Push factors drive people out of the origin.", color=C3, wait=0.8)
        self.play(LaggedStart(*[FadeIn(p) for p in pulls], lag_ratio=0.3), GrowArrow(pla), FadeIn(plt), run_time=1.2)
        self.caption("Pull factors draw them to the destination.", color=C2, wait=0.8)

        wall = Rectangle(width=0.25, height=1.0, stroke_color=GREY_A, fill_color=GREY_B, fill_opacity=0.8).move_to([-0.9, -1.5, 0])
        wl = T("intervening obstacle", 22, GREY_A).next_to(wall, DOWN, buff=0.12)
        town = Circle(radius=0.45, color=HI, stroke_width=3).set_fill(HI, 0.2).move_to([1.4, 0.3, 0])
        tl = T("intervening opportunity", 22, HI).next_to(town, UP, buff=0.12)
        self.play(FadeIn(wall), FadeIn(wl), FadeIn(town), FadeIn(tl), run_time=0.8)
        rng = np.random.default_rng(4)
        dots = VGroup(*[Dot(origin.get_center() + np.array([rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), 0]),
                            radius=0.09, color=CHALK) for _ in range(10)])
        self.play(FadeIn(dots), run_time=0.4)
        anims = []
        for i, d in enumerate(dots):
            if i < 2:
                path = [d.get_center(), [-2.5, -1.2, 0], [-1.15, -1.5 + 0.3 * i, 0]]
            elif i < 5:
                path = [d.get_center(), [-1.0, 0.6, 0], town.get_center() + np.array([0.2 * (i - 3), 0.0, 0])]
            else:
                path = [d.get_center(), [-1.0, 0.8 - 0.1 * i, 0], [2.6, 0.1 * i - 0.2, 0],
                        dest.get_center() + np.array([rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), 0])]
            m = VMobject().set_points_smoothly(path)
            anims.append(MoveAlongPath(d, m))
        self.play(LaggedStart(*anims, lag_ratio=0.1), run_time=2.6)
        self.caption("Obstacles stop some; a closer chance keeps others.", wait=1.2)
        self.caption("Migration = push + pull, minus what's in between.", color=HI, wait=1.4)
        self.ending("What pushes and pulls the migrants in your example?")
