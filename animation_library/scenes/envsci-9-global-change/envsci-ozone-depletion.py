import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "envsci-ozone-depletion",
    "title": "Stratospheric ozone depletion by CFCs",
    "courses": ["AP Environmental Science"],
    "unit": "EnvSci 9: Global Change",
    "ced_topics": ["9.1", "9.2"],
    "concept": "Stratospheric ozone absorbs harmful UV radiation; UV light breaks chlorine atoms off CFCs, and each Cl atom destroys ozone catalytically (Cl + O₃ → ClO + O₂, then ClO + O → Cl + O₂), so one chlorine atom can destroy many thousands of ozone molecules; the Montreal Protocol phased out CFCs",
    "description": "A CFC molecule drifts up into the stratospheric ozone layer; a UV arrow knocks a Cl atom off. The Cl atom hits an O₃ molecule, which becomes O₂ while ClO forms; a free O atom pulls the O off ClO, giving O₂ and freeing Cl again. The loop repeats on more ozone molecules while a counter of ozone destroyed ticks up, and the two reactions stay on the side panel.",
    "tags": ["ozone depletion", "stratospheric ozone", "CFCs", "chlorofluorocarbons", "chlorine catalyst", "UV radiation", "ozone hole", "Montreal Protocol", "UV-B", "skin cancer"],
    "aliases": ["how do CFCs destroy ozone", "why can one chlorine atom destroy so much ozone", "what is the difference between good and bad ozone"],
    "example": "Cl + O₃ → ClO + O₂ ; ClO + O → Cl + O₂",
}


def o3(pos):
    g = VGroup(*[atom("O", RED_C, radius=0.2, size=18) for _ in range(3)])
    g[0].shift(LEFT * 0.36)
    g[2].shift(RIGHT * 0.36)
    g[1].shift(UP * 0.22)
    return g.move_to(pos)


class EnvsciOzoneDepletion(BoardScene):
    def construct(self):
        self.title("Ozone depletion")
        layer = Rectangle(width=8.4, height=3.4, stroke_width=0, fill_color=BLUE_E, fill_opacity=0.35).move_to([-2.3, 0.6, 0])
        ll = T("stratosphere: ozone layer", 22, C1).move_to([-2.3, 2.5, 0])
        ground = Line([-6.6, -2.4, 0], [2.0, -2.4, 0], color=GREY_B, stroke_width=3)
        self.play(FadeIn(layer), FadeIn(ll), Create(ground), run_time=0.6)
        ozones = [o3(p) for p in ([-4.6, 1.5, 0], [-1.6, 1.8, 0], [0.4, 0.5, 0], [-3.4, -0.1, 0], [0.9, 1.9, 0])]
        self.play(*[FadeIn(o) for o in ozones], run_time=0.5)
        self.caption("High up, ozone (O₃) absorbs harmful UV light.", color=C1, wait=0.3)

        cfc = VGroup(atom("C", GREY_B, radius=0.22, size=18), atom("Cl", GREEN_C, radius=0.22, size=16),
                     atom("F", C4, radius=0.2, size=16))
        cfc[1].shift(UP * 0.38 + RIGHT * 0.18)
        cfc[2].shift(LEFT * 0.36 + DOWN * 0.1)
        cfc.move_to([-5.6, -2.0, 0])
        cl_lab = T("CFC", 22, CHALK).next_to(cfc, RIGHT, buff=0.15)
        self.play(FadeIn(cfc), FadeIn(cl_lab), run_time=0.4)
        self.play(cfc.animate.move_to([-5.4, 0.3, 0]), FadeOut(cl_lab), run_time=1.2)
        uv = Arrow([-6.4, 3.0, 0], cfc[1].get_center() + UL * 0.15, buff=0, color=C4, stroke_width=5)
        uvl = T("UV", 22, C4).next_to(uv.get_start(), RIGHT, buff=0.1)
        self.play(GrowArrow(uv), FadeIn(uvl), run_time=0.6)
        cl = cfc[1]
        self.play(cl.animate.shift(RIGHT * 0.5 + UP * 0.2), FadeOut(uv), FadeOut(uvl), run_time=0.5)
        self.caption("UV breaks a chlorine atom off the CFC.", color=GREEN_C, wait=0.2)

        panel = side_panel(T("Cl + O₃ → ClO + O₂", SMALL, GREEN_C), T("ClO + O → Cl + O₂", SMALL, HI),
                           T("Cl comes back: a catalyst", SMALL, CHALK), center_x=4.6, width=4.0, top=2.3, buff=0.35)
        counter_v = ValueTracker(0)
        counter = always_redraw(lambda: T(f"O₃ destroyed: {int(counter_v.get_value()):,}", SMALL, RED_C).move_to([4.6, -1.0, 0]))
        self.add(counter)
        for k, oz in enumerate(ozones[:4]):
            self.play(cl.animate.move_to(oz[0].get_center() + LEFT * 0.35), run_time=0.6 if k else 0.8)
            o_taken = oz[0]
            o2 = VGroup(oz[1], oz[2])
            self.play(o_taken.animate.next_to(cl, RIGHT, buff=0.0), o2.animate.shift(UP * 0.3).set_opacity(0.35),
                      *( [FadeIn(panel[0])] if k == 0 else []), run_time=0.5)
            free_o = atom("O", RED_C, radius=0.2, size=18).move_to(o_taken.get_center() + RIGHT * 1.0 + DOWN * 0.4)
            self.play(FadeIn(free_o), run_time=0.2)
            self.play(free_o.animate.next_to(o_taken, DOWN, buff=0.0), *( [FadeIn(panel[1])] if k == 0 else []), run_time=0.4)
            self.play(VGroup(o_taken, free_o).animate.shift(DOWN * 0.6 + RIGHT * 0.3).set_opacity(0.35),
                      counter_v.animate.set_value(k + 1), run_time=0.4)
            if k == 0:
                self.play(FadeIn(panel[2]), run_time=0.4)
                self.caption("Cl is freed again and attacks the next O₃.", color=GREEN_C, wait=0.2)
        self.play(counter_v.animate.set_value(100000), run_time=1.2)
        self.caption("One Cl atom can destroy about 100,000 O₃.", color=RED_C, wait=0.4)
        mp = VGroup(T("Montreal Protocol:", 24, C2), T("CFCs phased out", 24, C2)).arrange(DOWN, buff=0.08).move_to([4.6, -1.9, 0])
        self.play(FadeIn(mp), run_time=0.5)
        self.caption("Banning CFCs lets the ozone layer recover.", color=C2, wait=1.2)
        self.ending("Which reaction step is your question about?")
