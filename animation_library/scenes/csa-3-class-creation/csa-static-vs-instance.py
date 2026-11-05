import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csa-static-vs-instance",
    "title": "Static (class) variables vs instance variables",
    "courses": ["AP Computer Science A"],
    "unit": "CSA 3: Class Creation",
    "ced_topics": ["3.7"],
    "concept": "A static variable belongs to the class and has one copy shared by every object, while each object gets its own copy of every instance variable",
    "description": "Three calls new Dog(\"Rex\"), new Dog(\"Bo\"), new Dog(\"Kit\") each make an object with its own name, while the single static count in the Dog class box ticks 1, 2, 3 and every object points to that same shared count.",
    "tags": ["static variable", "class variable", "instance variable", "static vs instance", "shared variable", "object counter", "static method", "one copy per class", "static keyword"],
    "aliases": ["what does static mean in java", "why do all objects share this variable", "difference between static and instance variables"],
    "example": "class Dog with static int count and instance variable name; three dogs make count 3",
}


def jcode(lines, size=30):
    """code() with leading spaces kept as indentation."""
    g = code(lines, size=size)
    txt = g[1]
    one = Text("x", font="monospace", font_size=size).width
    adv = (Text("x" * 11, font="monospace", font_size=size).width - one) / 10
    for i, s in enumerate(lines):
        n = len(s) - len(s.lstrip(" "))
        if n:
            txt[i].shift(RIGHT * adv * n)
    bg = SurroundingRectangle(txt, buff=0.25, color=GREY_D, stroke_width=2, fill_color=BLACK, fill_opacity=0.25,
                              corner_radius=0.1)
    return VGroup(bg, txt)


class CsaStaticVsInstance(BoardScene):
    def goto(self, i, run_time=0.4):
        y = self.txt[i].get_center()[1]
        x = self.txt.get_center()[0]
        if self.bar is None:
            self.bar = Rectangle(width=self.txt.width + 0.3, height=0.5, stroke_width=0, fill_color=HI,
                                 fill_opacity=0.25).move_to([x, y, 0])
            self.play(FadeIn(self.bar), run_time=run_time)
        else:
            self.play(self.bar.animate.move_to([x, y, 0]), run_time=run_time)

    def construct(self):
        self.title("static vs instance variables")
        lines = ["public class Dog {", "    private static int count = 0;", "    private String name;",
                 "    public Dog(String n) {", "        name = n;", "        count++;", "    }", "}"]
        panel = jcode(lines, size=24).move_to([-3.25, 0.9, 0])
        self.txt = panel[1]
        self.bar = None
        self.play(FadeIn(panel), run_time=0.7)

        cls = RoundedRectangle(width=3.0, height=1.3, corner_radius=0.15, stroke_color=HI, stroke_width=3,
                               fill_color=HI, fill_opacity=0.12).move_to([3.65, 2.05, 0])
        ctit = T("Dog class", SMALL, HI).next_to(cls.get_top(), DOWN, buff=0.1)
        cval = T("count: 0", MID).next_to(ctit, DOWN, buff=0.15)
        self.goto(1)
        self.play(FadeIn(VGroup(cls, ctit, cval)), run_time=0.7)
        self.caption("A static variable belongs to the class: one copy.", wait=1.0)

        names = ["Rex", "Bo", "Kit"]
        xs = [1.45, 3.65, 5.85]
        objs = VGroup()
        call = Text('new Dog("Rex");', font="monospace", font_size=30, color=C2).move_to([-3.25, -1.9, 0])
        for k, (nm, x) in enumerate(zip(names, xs)):
            fast = k == 2
            rt = 0.3 if fast else 0.5
            newcall = Text(f'new Dog("{nm}");', font="monospace", font_size=30, color=C2).move_to(call)
            if k == 0:
                self.play(FadeIn(call), run_time=rt)
            else:
                self.play(Transform(call, newcall), run_time=rt)
            box_ = RoundedRectangle(width=1.95, height=1.3, corner_radius=0.12, stroke_color=C1, stroke_width=3,
                                    fill_color=C1, fill_opacity=0.12).move_to([x, -1.2, 0])
            t = T("Dog", SMALL, C1).next_to(box_.get_top(), DOWN, buff=0.1)
            nv = T("name: ?", SMALL).next_to(t, DOWN, buff=0.15)
            link_ = DashedLine(box_.get_top(), cls.get_bottom() + RIGHT * (x - 3.65) * 0.3, color=GREY_B, stroke_width=2)
            self.goto(3, rt)
            self.play(FadeIn(VGroup(box_, t, nv), shift=UP * 0.2), Create(link_), run_time=rt + 0.2)
            self.goto(4, rt)
            self.play(Transform(nv, T(f"name: {nm}", SMALL, C2).move_to(nv)), run_time=rt)
            self.goto(5, rt)
            self.play(Transform(cval, T(f"count: {k + 1}", MID, HI).move_to(cval)), Indicate(cls, color=HI, scale_factor=1.05),
                      run_time=rt + 0.2)
            objs.add(VGroup(box_, t, nv, link_))
            if k == 0:
                self.caption("Each new Dog gets its own name variable.", wait=0.8)
            if k == 1:
                self.caption("Every constructor call adds 1 to the shared count.", wait=0.8)
        self.play(FadeOut(self.bar), run_time=0.3)
        self.caption("Three dogs, three names, but only one count: 3.", wait=1.5)
        self.caption("A static method has no this, so it can't use name.", wait=1.5)
        self.ending("Should your variable be one per object or one per class?")
