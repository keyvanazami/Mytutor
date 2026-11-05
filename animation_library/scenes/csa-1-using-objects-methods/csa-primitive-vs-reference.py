import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-primitive-vs-reference",
    "title": "Primitive variables vs reference variables (aliasing)",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 1: Using Objects and Methods",
    "ced_topics": ["1.2", "1.13"],
    "concept": "A primitive variable holds its value directly, so assignment copies the value; an object variable holds a reference, so assignment copies the reference and both names alias the same object",
    "description": "Code runs line by line next to memory boxes: int b = a copies 5 and changing b to 9 leaves a at 5; Dog d1 = new Dog(\"Rex\") stores an arrow to a Dog object, Dog d2 = d1 copies the arrow so both point at one object, and d2.setName(\"Max\") changes the name that d1 sees too.",
    "tags": ["primitive vs reference", "reference variable", "aliasing", "object reference", "int copy", "two variables same object", "new keyword", "memory boxes", "null reference"],
    "aliases": ["why did changing one object change the other", "what does assigning an object variable do", "difference between int and object variables"],
    "example": "int a = 5; int b = a; b = 9; Dog d1 = new Dog(\"Rex\"); Dog d2 = d1; d2.setName(\"Max\");",
}


def var_box(name, val, color, w=1.4):
    b = Rectangle(width=w, height=0.85, stroke_color=color, stroke_width=3, fill_color=color, fill_opacity=0.18)
    n = T(name, MID, color).next_to(b, LEFT, buff=0.2)
    v = T(val, MID).move_to(b)
    return VGroup(b, n, v)


class CsaPrimitiveVsReference(BoardScene):
    def goto(self, i, run_time=0.5):
        y = self.txt[i].get_center()[1]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.56, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([self.txt.get_center()[0], y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([self.txt.get_center()[0], y, 0]), run_time=run_time)

    def construct(self):
        self.title("Primitives vs references")
        lines = ["int a = 5;", "int b = a;", "b = 9;", 'Dog d1 = new Dog("Rex");', "Dog d2 = d1;", 'd2.setName("Max");']
        panel = code(lines, size=32).move_to([-3.35, 0.1, 0])
        self.txt = panel[1]
        self.bar = None
        self.play(FadeIn(panel), run_time=0.7)

        a = var_box("a", "5", C1).move_to([1.6, 2.2, 0])
        b = var_box("b", "5", C1).move_to([1.6, 1.1, 0])
        self.goto(0)
        self.play(FadeIn(a), run_time=0.5)
        self.goto(1)
        self.play(TransformFromCopy(a[2], b[2]), FadeIn(b[0]), FadeIn(b[1]), run_time=0.8)
        self.caption("A primitive variable keeps its value in its box.", wait=1.2)
        self.goto(2)
        self.play(Transform(b[2], T("9", MID, HI).move_to(b[0])), Indicate(a[2], color=C2), run_time=0.8)
        self.caption("b = a copied the 5, so changing b leaves a alone.", wait=1.4)

        d1 = var_box("d1", "", C2, w=1.0).move_to([1.4, -0.4, 0])
        d2 = var_box("d2", "", C2, w=1.0).move_to([1.4, -1.9, 0])
        obj = VGroup(RoundedRectangle(width=3.0, height=1.7, corner_radius=0.15, stroke_color=C3, stroke_width=3,
                                      fill_color=C3, fill_opacity=0.15))
        otitle = T("Dog", SMALL, C3).next_to(obj[0].get_top(), DOWN, buff=0.12)
        oname = T('name: "Rex"', SMALL).move_to(obj[0]).shift(DOWN * 0.2)
        obj.add(otitle, oname).move_to([4.9, -1.15, 0])
        dot1 = Dot(d1[0].get_center(), color=C2)
        dot2 = Dot(d2[0].get_center(), color=C2)
        ar1 = Arrow(dot1.get_center(), obj[0].get_left() + UP * 0.35, buff=0.05, color=C2, stroke_width=4)
        ar2 = Arrow(dot2.get_center(), obj[0].get_left() + DOWN * 0.35, buff=0.05, color=C2, stroke_width=4)
        self.goto(3)
        self.play(FadeIn(d1), FadeIn(obj, shift=LEFT * 0.3), run_time=0.8)
        self.play(FadeIn(dot1), GrowArrow(ar1), run_time=0.7)
        self.caption("An object variable stores a reference: an arrow.", wait=1.2)
        self.goto(4)
        self.play(FadeIn(d2), FadeIn(dot2), GrowArrow(ar2), run_time=0.9)
        self.caption("d2 = d1 copies the arrow: two names, one Dog.", wait=1.4)
        self.goto(5)
        self.play(Transform(oname, T('name: "Max"', SMALL, HI).move_to(oname)), Indicate(ar1, color=HI),
                  Indicate(ar2, color=HI), run_time=1.0)
        self.caption("Change it through d2 and d1 sees the change too.", wait=1.6)
        self.ending("In your code, is it a copied value or a shared object?")
