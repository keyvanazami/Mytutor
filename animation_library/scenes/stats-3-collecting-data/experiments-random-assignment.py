import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "experiments-random-assignment",
    "title": "Experiments: random assignment, control groups and causation",
    "courses": ["AP Statistics"],
    "unit": "Stats 3: Collecting data",
    "ced_topics": ["3.2", "3.5", "3.6", "3.7"],
    "concept": "In an experiment the researcher imposes treatments; randomly assigning subjects to treatment and control groups balances confounding variables so a difference in response can be blamed on the treatment",
    "description": "Twenty volunteers (some already athletic, shown in orange) are shuffled at random into a new-drink group and a water group; both groups end up with a similar mix, the groups are compared, and an observational study where athletes chose the drink is shown to be confounded.",
    "tags": ["experiment", "random assignment", "control group", "treatment", "confounding variable", "observational study", "cause and effect", "placebo", "blinding", "completely randomized design", "replication"],
    "aliases": ["why randomly assign", "experiment vs observational study", "can we conclude causation"],
    "example": "20 volunteers, sports drink vs water, some already athletic",
}


class ExperimentsRandomAssignment(BoardScene):
    def construct(self):
        self.title("Experiments and random assignment")
        athletic = {1, 4, 6, 9, 12, 15, 17, 18}
        people = VGroup()
        for i in range(20):
            col = C3 if i in athletic else C1
            people.add(VGroup(Circle(0.13, color=col, fill_opacity=1), Line(UP * 0.0, DOWN * 0.35, color=col, stroke_width=4)).arrange(DOWN, buff=0))
        people.arrange_in_grid(2, 10, buff=(0.35, 0.4)).move_to([0, 1.5, 0])
        key = T("orange = already athletic", SMALL, C3).next_to(people, UP, buff=0.25)
        self.play(FadeIn(people, lag_ratio=0.05), Write(key), run_time=1.3)
        self.caption("20 volunteers. Does a new drink improve endurance?", wait=1.2)

        rng = np.random.default_rng(5)
        order = rng.permutation(20)
        a_box = RoundedRectangle(width=5.6, height=1.6, corner_radius=0.2, color=C2).move_to([-3.4, -1.3, 0])
        b_box = RoundedRectangle(width=5.6, height=1.6, corner_radius=0.2, color=GREY_B).move_to([3.4, -1.3, 0])
        a_lab = T("new drink", SMALL, C2).next_to(a_box, UP, buff=0.08)
        b_lab = T("water (control)", SMALL, GREY_A).next_to(b_box, UP, buff=0.08)
        self.play(Create(a_box), Create(b_box), Write(a_lab), Write(b_lab))
        moves = []
        for k, i in enumerate(order):
            box = a_box if k < 10 else b_box
            slot = k % 10
            target = box.get_center() + np.array([-2.25 + slot * 0.5, 0, 0])
            moves.append(people[i].animate.move_to(target))
        self.caption("Randomly assign: shuffle and deal into two groups.", wait=0)
        self.play(LaggedStart(*moves, lag_ratio=0.08), run_time=2.6)
        na = sum(1 for k, i in enumerate(order) if k < 10 and i in athletic)
        tally = T(f"athletic: {na} vs {len(athletic) - na}", SMALL, C3).move_to([0, -2.6, 0])
        self.play(Write(tally))
        self.caption("Chance spreads the athletes out, so the groups start alike.", wait=1.6)
        self.caption("Then a big difference in endurance can be blamed on the drink.", color=HI, wait=1.6)
        self.clear_board()

        obs = side_panel(T("Observational study:", MID, C3), T("athletes chose the drink themselves", SMALL),
                         T("→ fitness is confounded with the drink", SMALL, C3), T("→ can't conclude cause", SMALL, C3),
                         center_x=0, width=10, top=1.8)
        self.play(Write(obs), run_time=2)
        self.caption("Only random assignment lets you say 'causes'.", color=HI, wait=2)
        self.ending("Did the researcher assign treatments at random?")
