import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "hugeo-rostow-stages",
    "title": "Rostow's stages of economic growth",
    "courses": ["AP Human Geography"],
    "unit": "HuGeo 7: Industrial and Economic Development Patterns and Processes",
    "ced_topics": ["7.5"],
    "concept": "Rostow's modernization model says every country passes through five stages: traditional society, preconditions for take-off, take-off, drive to maturity, and high mass consumption; critics note it assumes one Western path and ignores colonial history and global connections",
    "description": "A five-step staircase is built and a country marker climbs it step by step while each stage is labelled with what changes: 1 traditional society (subsistence farming), 2 preconditions for take-off (infrastructure, investment), 3 take-off (one or two industries grow fast, e.g. textiles), 4 drive to maturity (diversified industry, technology spreads), 5 high mass consumption (services, consumer goods). A final note lists the main criticism.",
    "tags": ["Rostow's stages of growth", "modernization model", "take-off stage", "high mass consumption", "drive to maturity", "traditional society", "theories of development", "economic development", "critique of Rostow", "stages of development"],
    "aliases": ["what are Rostow's five stages", "what happens in the take-off stage", "criticisms of Rostow's model"],
    "example": "a country climbing from subsistence farming to a service-based consumer economy",
}


class HugeoRostowStages(BoardScene):
    def construct(self):
        self.title("Rostow's stages of growth")
        stages = [("1 traditional society", "subsistence farming"),
                  ("2 preconditions for take-off", "roads, schools, investment"),
                  ("3 take-off", "a few industries boom"),
                  ("4 drive to maturity", "industry diversifies"),
                  ("5 high mass consumption", "services, consumer goods")]
        cols = [GREY_B, C1, C3, C2, HI]
        w, h = 1.15, 0.9
        x0, y0 = -6.4, -2.55
        steps = VGroup()
        for i, col in enumerate(cols):
            r = Rectangle(width=w, height=h * (i + 1), stroke_color=col, stroke_width=3, fill_color=col, fill_opacity=0.25)
            r.move_to([x0 + w * (i + 0.5), y0 + h * (i + 1) / 2, 0])
            r.add(T(str(i + 1), SMALL, col).move_to(r.get_bottom() + UP * 0.35))
            steps.add(r)
        labs = VGroup(*[VGroup(T(name, SMALL, col), T(sub, 22, GREY_A)).arrange(DOWN, aligned_edge=LEFT, buff=0.06)
                        for (name, sub), col in zip(stages, cols)])
        labs.arrange(DOWN, aligned_edge=LEFT, buff=0.22).move_to([2.9, -0.1, 0])
        fit_width(labs, 6.6)
        ball = Circle(radius=0.2, color=CHALK, stroke_width=3).set_fill(CHALK, 0.8)
        ball.move_to([steps[0].get_center()[0], steps[0].get_top()[1] + 0.2, 0])
        self.play(Create(steps[0]), FadeIn(labs[0]), FadeIn(ball), run_time=0.8)
        caps = ["Stage 1: farming for survival, little technology.",
                "Stage 2: infrastructure and investment arrive.",
                "Stage 3: take-off, a few industries grow fast.",
                "Stage 4: industry spreads to many sectors.",
                "Stage 5: services and mass consumer goods."]
        self.caption(caps[0], wait=0.7)
        for i in range(1, 5):
            self.play(Create(steps[i]), FadeIn(labs[i]), labs[i - 1].animate.set_opacity(0.55), run_time=0.6)
            target = [steps[i].get_center()[0], steps[i].get_top()[1] + 0.2, 0]
            path = ArcBetweenPoints(ball.get_center(), np.array(target), angle=-PI / 2)
            self.play(MoveAlongPath(ball, path), run_time=0.7)
            self.caption(caps[i], color=cols[i], wait=0.7)
        self.play(labs.animate.set_opacity(1), run_time=0.4)
        self.caption("Critics: assumes one Western path for every country.", wait=1.4)
        self.ending("Which stage describes the country in your question?")
