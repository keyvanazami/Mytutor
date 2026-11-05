import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from style import *  # noqa: E402,F403

META = {
    "id": "csp-public-key-encryption",
    "title": "Public key encryption: lock with the public key, open with the private key",
    "courses": ["AP Computer Science Principles"],
    "unit": "CSP 5: Impact of Computing",
    "ced_topics": ["5.6"],
    "concept": "Public key (asymmetric) encryption pairs a public key that anyone can use to encrypt with a private key that only the receiver holds to decrypt, so the sender never needs the receiver's secret",
    "description": "Bob makes a key pair: open padlocks (his public key) are handed to Alice and even to the eavesdropper Eve, while the private key stays with Bob; Alice snaps a padlock shut on her message box, the box travels past Eve whose copy of the public key cannot open it, and Bob's private key unlocks it.",
    "tags": ["public key encryption", "asymmetric encryption", "private key", "encryption and decryption", "safe computing", "eavesdropper", "padlock analogy", "secure messages", "HTTPS"],
    "aliases": ["how does public key encryption work", "which key encrypts and which decrypts", "why can't someone with the public key read the message"],
    "example": "Alice sends Bob a message locked with Bob's public key; Eve intercepts it",
}


def padlock(color, closed=False, s=1.5):
    body = RoundedRectangle(width=0.6 * s, height=0.48 * s, corner_radius=0.06, stroke_color=color, stroke_width=3,
                            fill_color=color, fill_opacity=0.6)
    sh = Arc(radius=0.2 * s, start_angle=0, angle=PI, color=color, stroke_width=5)
    sh.next_to(body, UP, buff=0)
    if not closed:
        sh.shift(UP * 0.14 * s + RIGHT * 0.12 * s)
    return VGroup(body, sh)


def key(color, s=1.5):
    ring = Circle(radius=0.14 * s, color=color, stroke_width=5)
    shaft = Line(ring.get_right(), ring.get_right() + RIGHT * 0.5 * s, color=color, stroke_width=5)
    tooth = Line(shaft.get_end(), shaft.get_end() + DOWN * 0.15 * s, color=color, stroke_width=5)
    return VGroup(ring, shaft, tooth)


class CspPublicKeyEncryption(BoardScene):
    def construct(self):
        self.title("Public key encryption")
        alice = VGroup(Circle(radius=0.45, color=C1, stroke_width=3).set_fill(C1, 0.3), T("Alice", MID, C1))
        alice[1].next_to(alice[0], DOWN, buff=0.12)
        alice.move_to([-5.3, 1.2, 0])
        bob = VGroup(Circle(radius=0.45, color=C2, stroke_width=3).set_fill(C2, 0.3), T("Bob", MID, C2))
        bob[1].next_to(bob[0], DOWN, buff=0.12)
        bob.move_to([5.3, 1.2, 0])
        eve = VGroup(Circle(radius=0.45, color=C4, stroke_width=3).set_fill(C4, 0.3), T("Eve", MID, C4))
        eve[1].next_to(eve[0], DOWN, buff=0.12)
        eve.move_to([0, -1.6, 0])
        wire = DashedLine([-4.6, 1.2, 0], [4.6, 1.2, 0], color=GREY_B, stroke_width=2)
        self.play(FadeIn(alice), FadeIn(bob), FadeIn(eve), Create(wire), run_time=0.8)

        priv = key(C3).move_to(bob[0].get_center() + DOWN * 1.6)
        plab = T("private key", SMALL, C3).next_to(priv, DOWN, buff=0.12)
        pub = padlock(C2).move_to(bob[0].get_center() + UP * 1.15)
        publab = T("public key", SMALL, C2).next_to(pub, LEFT, buff=0.2)
        self.play(FadeIn(pub, scale=0.5), FadeIn(publab), FadeIn(priv, scale=0.5), FadeIn(plab), run_time=0.8)
        self.caption("Bob makes a key pair: one public, one private.", wait=0.8)
        pa = pub.copy()
        pe = pub.copy()
        self.play(pa.animate.move_to(alice[0].get_center() + UP * 1.15 + RIGHT * 0.9),
                  pe.animate.move_to(eve[0].get_center() + RIGHT * 1.2), FadeOut(publab), run_time=1.0)
        self.caption("Anyone can have the public key, even Eve.", wait=0.8)

        msg = VGroup(Rectangle(width=1.8, height=0.9, stroke_color=CHALK, stroke_width=3, fill_color=GREY_D, fill_opacity=0.8),
                     T("meet at 3", SMALL))
        msg[1].move_to(msg[0])
        msg.move_to(alice[0].get_center() + RIGHT * 1.8 + DOWN * 0.1)
        self.play(FadeIn(msg), run_time=0.5)
        closed = padlock(C2, closed=True).next_to(msg, UP, buff=-0.2)
        self.play(Transform(pa, closed), run_time=0.7)
        self.play(msg[1].animate.set_opacity(0), msg[0].animate.set_fill(C2, 0.35), run_time=0.4)
        self.caption("Alice locks her message with Bob's public key.", wait=0.6)

        parcel = VGroup(msg, pa)
        self.play(parcel.animate.move_to([0, 1.25, 0]), run_time=0.9)
        try_ = Arrow(pe.get_top(), parcel.get_bottom(), buff=0.1, color=C4, stroke_width=4)
        no = T("can't open", SMALL, C4).next_to(try_, RIGHT, buff=0.15)
        self.play(GrowArrow(try_), FadeIn(no), Wiggle(pa), run_time=0.9)
        self.caption("A public key only locks; Eve can't unlock it.", wait=0.8)
        self.play(FadeOut(try_), FadeOut(no), parcel.animate.move_to(bob[0].get_center() + LEFT * 2.3), run_time=0.9)
        self.play(priv.animate.next_to(msg, DOWN, buff=0.25), FadeOut(plab), run_time=0.6)
        opened = padlock(C2).move_to(pa).shift(UP * 0.15)
        self.play(Transform(pa, opened), msg[1].animate.set_opacity(1).set_color(HI), msg[0].animate.set_fill(GREY_D, 0.8),
                  run_time=0.7)
        self.caption("Only Bob's private key unlocks the message.", wait=1.3)
        self.ending("In your question, who owns the key that decrypts?")
