import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "gov-political-socialization",
    "title": "Political socialization: where political beliefs come from",
    "courses": ["AP United States Government and Politics"],
    "unit": "Gov 4: American Political Ideologies and Beliefs",
    "ced_topics": ["4.2", "4.3", "4.4"],
    "concept": "Political socialization is the lifelong process by which people form political attitudes through agents such as family, schools, peers, media, religious and civic groups; shared events can shape a whole generation (generational effects) and views can shift with age and life stage (life-cycle effects)",
    "description": "A person sits in the centre and six agents of socialization (family, school, peers, media, religious groups, civic and social groups) arrive one at a time, each sending dots of influence into the person, with family arriving first and largest. A timeline below then shows a row of people of the same age all shifting together after a major event (generational effect), and one person's marker moving as they age (life-cycle effect). No direction on any issue is implied.",
    "tags": ["political socialization", "agents of socialization", "family influence", "generational effects", "life-cycle effects", "political events and ideology", "core values", "political attitudes", "globalization and socialization", "public opinion formation"],
    "aliases": ["what are agents of political socialization", "what is a generational effect", "how do people form political beliefs"],
    "example": "family, school, peers, media, religion, civic groups; a major event shaping one generation",
}


class GovPoliticalSocialization(BoardScene):
    def construct(self):
        self.title("Political socialization")
        center = np.array([-2.4, 0.55, 0])
        you = VGroup(Circle(radius=0.55, color=HI, stroke_width=4).set_fill(HI, 0.25).move_to(center),
                     T("a person", 22, HI))
        you[1].next_to(you[0], DOWN, buff=0.1)
        self.play(FadeIn(you))
        agents = [("family", C3), ("school", C1), ("peers", C2), ("media", C4), ("religious groups", GREY_A),
                  ("civic groups", TEAL_B)]
        boxes = VGroup()
        for i, (name, col) in enumerate(agents):
            ang = PI / 2 + i * TAU / 6
            b = box(name, col, size=22).move_to(center + np.array([2.7 * np.cos(ang), 1.75 * np.sin(ang), 0]))
            boxes.add(b)
        caps = {0: "Family usually comes first and matters most.", 1: "Schools teach civic values and how government works.",
                3: "Media and peers add their influences.", 5: "Religious and civic groups shape views too."}
        for i, b in enumerate(boxes):
            n = 5 if i == 0 else 3
            dots = VGroup(*[Dot(b.get_center(), radius=0.07, color=agents[i][1]) for _ in range(n)])
            self.play(FadeIn(b), run_time=0.35)
            self.play(LaggedStart(*[d.animate.move_to(center + 0.25 * np.array([np.cos(k), np.sin(k), 0]))
                                    for k, d in enumerate(dots)], lag_ratio=0.15), run_time=0.6)
            self.play(FadeOut(dots), you[0].animate.set_fill(HI, min(0.25 + 0.08 * (i + 1), 0.7)), run_time=0.25)
            if i in caps:
                self.caption(caps[i], color=agents[i][1], wait=0.5)
        # generational vs life-cycle
        panel_x = 3.9
        tl = Line([panel_x - 2.5, -1.3, 0], [panel_x + 2.5, -1.3, 0], color=GREY_B, stroke_width=3)
        tlab = T("views on an issue", 22, GREY_A).next_to(tl, DOWN, buff=0.12)
        gen = VGroup(*[Dot([panel_x - 1.0 + 0.25 * k, -1.3 + 0.0, 0], radius=0.1, color=C1) for k in range(6)])
        gl = T("one generation", 22, C1).move_to([panel_x, 1.9, 0])
        ev = box("major event", RED, size=22).move_to([panel_x, 0.8, 0])
        self.play(Create(tl), FadeIn(tlab), FadeIn(gen), FadeIn(gl), run_time=0.7)
        self.play(FadeIn(ev, shift=DOWN * 0.3))
        self.play(*[d.animate.shift(RIGHT * 1.1) for d in gen], run_time=1.0)
        self.caption("Generational effect: a shared event shifts a cohort.", color=C1, wait=1.0)
        life = Dot([panel_x - 1.1, -0.5, 0], radius=0.12, color=C3)
        ll = T("one person aging", 22, C3).next_to(life, UP, buff=0.12)
        self.play(FadeIn(life), FadeIn(ll))
        self.play(life.animate.shift(RIGHT * 1.8), ll.animate.shift(RIGHT * 1.8), run_time=1.2)
        self.caption("Life-cycle effect: views can change with life stage.", color=C3, wait=1.2)
        self.ending("Which agent or effect does your question describe?")
