"""Shared look for the prebuilt library scenes (trusted repo code).

Every scene draws on the same dark green chalkboard as the tutor's
board (frontend/board.css) and uses Text only, so the library renders
without a LaTeX install. Fractions, axes numbers and formulas are built
from Text pieces here.
"""
from manim import *  # noqa: F401,F403
import numpy as np
import os
import sys

BOARD = "#24412f"
CHALK = WHITE
HI = YELLOW          # the thing to look at
C1 = BLUE_B          # first curve / quantity
C2 = GREEN_B         # second curve / quantity
C3 = ORANGE          # spot to check (matches the board's orange highlight)
C4 = PINK
BIG = 40
MID = 32
SMALL = 26


FONT = "sans-serif"


def T(text, size=MID, color=CHALK, **kw):
    """Chalk text."""
    kw.setdefault("font", FONT)
    return Text(text, font_size=size, color=color, **kw)


def frac(num, den, size=MID, color=CHALK):
    """A stacked fraction built from Text (no LaTeX)."""
    n = T(num, size, color) if isinstance(num, str) else num
    d = T(den, size, color) if isinstance(den, str) else den
    width = max(n.width, d.width) + 0.15
    bar = Line(LEFT * width / 2, RIGHT * width / 2, color=color, stroke_width=3)
    n.next_to(bar, UP, buff=0.1)
    d.next_to(bar, DOWN, buff=0.1)
    return VGroup(n, bar, d)


def row(*parts, buff=0.15):
    """Pieces (str or mobjects) side by side, centred on a line."""
    mobs = [T(p) if isinstance(p, str) else p for p in parts]
    return VGroup(*mobs).arrange(RIGHT, buff=buff)


def board_axes(x_range=(-1, 6, 1), y_range=(-1, 5, 1), x_len=8.0, y_len=5.0,
               numbers=True, x_label="x", y_label="y", size=22):
    """Axes with Text tick numbers and axis letters."""
    ax = Axes(
        x_range=list(x_range), y_range=list(y_range), x_length=x_len, y_length=y_len,
        axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True,
                     "tip_length": 0.18, "include_numbers": False},
    )
    extras = VGroup()
    # where the axes cross (0, or the nearest end when 0 is off the range)
    x0 = min(max(0, x_range[0]), x_range[1])
    y0 = min(max(0, y_range[0]), y_range[1])
    if numbers:
        for x in np.arange(x_range[0], x_range[1] + 1e-9, x_range[2]):
            if abs(x - x0) < 1e-9:
                continue
            extras.add(T(_num(x), size, GREY_A).next_to(ax.c2p(x, y0), DOWN, buff=0.12))
        for y in np.arange(y_range[0], y_range[1] + 1e-9, y_range[2]):
            if abs(y - y0) < 1e-9:
                continue
            extras.add(T(_num(y), size, GREY_A).next_to(ax.c2p(x0, y), LEFT, buff=0.12))
    if x_label:
        extras.add(T(x_label, size + 4, GREY_A).next_to(ax.x_axis.get_end(), RIGHT, buff=0.12))
    if y_label:
        extras.add(T(y_label, size + 4, GREY_A).next_to(ax.y_axis.get_end(), RIGHT, buff=0.15))
    return ax, extras


def side_panel(*mobs, width=5.6, center_x=3.9, top=2.4, buff=0.4):
    """Stack text/mobjects in the right-hand panel (graph on the left),
    shrunk to fit so nothing runs off the board."""
    mobs = [T(m) if isinstance(m, str) else m for m in mobs]
    g = VGroup(*mobs).arrange(DOWN, aligned_edge=LEFT, buff=buff)
    if g.width > width:
        g.scale_to_fit_width(width)
    g.move_to([center_x, 0, 0]).align_to([0, top, 0], UP)
    return g


def deriv(f, x, h=1e-5):
    return (f(x + h) - f(x - h)) / (2 * h)


def tangent_line(ax, f, x0, length=3.0, color=None, stroke_width=3):
    """A tangent segment of the graph of f at x0, ``length`` long on screen."""
    p = np.array(ax.c2p(x0, f(x0)))
    q = np.array(ax.c2p(x0 + 1e-3, f(x0) + 1e-3 * deriv(f, x0)))
    d = (q - p) / np.linalg.norm(q - p)
    return Line(p - d * length / 2, p + d * length / 2, color=color or C3, stroke_width=stroke_width)


def open_dot(point, color=None, radius=0.09):
    """A hollow circle for a missing point."""
    return Circle(radius=radius, color=color or C1, stroke_width=4).set_fill(BOARD, 1).move_to(point)


def _num(v):
    return str(int(round(v))) if abs(v - round(v)) < 1e-9 else f"{v:g}"


def _report_off_frame(scene):
    """Development aid: say which pieces stick out of the frame."""
    hw, hh = config.frame_width / 2 + 0.05, config.frame_height / 2 + 0.05
    for m in scene.mobjects:
        for part in m.get_family():
            if not isinstance(part, Text) and part is not m:
                continue
            if part.width == 0:
                continue
            l, r = part.get_left()[0], part.get_right()[0]
            b, t = part.get_bottom()[1], part.get_top()[1]
            if l < -hw or r > hw or b < -hh or t > hh:
                name = getattr(part, "text", type(part).__name__)
                print(f"OFFFRAME {type(scene).__name__}: {name!r} x[{l:.1f},{r:.1f}] y[{b:.1f},{t:.1f}]", file=sys.stderr)


class BoardScene(Scene):
    """Base for every library scene: chalkboard colour + caption helpers."""

    def play(self, *args, **kwargs):
        super().play(*args, **kwargs)
        if os.environ.get("LIBRARY_FRAME_CHECK"):
            _report_off_frame(self)

    def setup(self):
        self.camera.background_color = BOARD
        self._caption = None
        self._title = None

    def title(self, text, size=BIG):
        new = T(text, size, HI).to_edge(UP, buff=0.35)
        if self._title is None:
            self.play(Write(new), run_time=1)
        else:
            self.play(ReplacementTransform(self._title, new), run_time=0.8)
        self._title = new
        return new

    def caption(self, text, size=MID, wait=2.0, color=CHALK):
        """One line at the bottom that replaces the previous one."""
        new = T(text, size, color)
        if new.width > 13:
            new.scale_to_fit_width(13)
        new.to_edge(DOWN, buff=0.35)
        if self._caption is None:
            self.play(FadeIn(new, shift=UP * 0.2), run_time=0.7)
        else:
            self.play(FadeOut(self._caption), FadeIn(new, shift=UP * 0.2), run_time=0.7)
        self._caption = new
        if wait:
            self.wait(wait)
        return new

    def clear_board(self, keep_title=True):
        keep = [m for m in (self._title,) if keep_title and m is not None]
        gone = [m for m in self.mobjects if m not in keep]
        if gone:
            self.play(*[FadeOut(m) for m in gone], run_time=0.6)
        self._caption = None

    def ending(self, text="Now try it on your own step."):
        self.caption(text, color=HI, wait=2.5)


# -- statistics helpers --

def hist_bars(ax, lefts, counts, width, color=None, opacity=0.6):
    """Histogram bars on axes ``ax``: one bar per (left edge, count)."""
    g = VGroup()
    for x, c in zip(lefts, counts):
        if c <= 0:
            continue
        p0, p1 = ax.c2p(x, 0), ax.c2p(x + width, c)
        r = Rectangle(width=p1[0] - p0[0], height=p1[1] - p0[1], stroke_color=BOARD, stroke_width=2,
                      fill_color=color or C1, fill_opacity=opacity)
        r.move_to([(p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, 0])
        g.add(r)
    return g


def number_line(lo, hi, step, length=10.0, size=22, label_every=1):
    """A plain number line with Text numbers under it."""
    nl = NumberLine(x_range=[lo, hi, step], length=length, color=GREY_B, include_numbers=False,
                    include_tip=False, stroke_width=2)
    vals = np.arange(lo, hi + 1e-9, step)
    nums = VGroup(*[T(_num(v), size, GREY_A).next_to(nl.n2p(v), DOWN, buff=0.15)
                    for i, v in enumerate(vals) if i % label_every == 0])
    return nl, nums


def dot_plot(nl, values, color=None, radius=0.1, gap=0.24):
    """Dots stacked over a number line, one per value."""
    seen: dict = {}
    g = VGroup()
    for v in values:
        k = seen.get(v, 0)
        seen[v] = k + 1
        g.add(Dot(nl.n2p(v) + UP * (0.25 + k * gap), radius=radius, color=color or C1))
    return g


def normal_pdf(z):
    return np.exp(-z * z / 2) / np.sqrt(2 * np.pi)


def normal_axes(mu=0.0, sd=1.0, x_len=10.0, y_len=3.2, size=22, labels=True, z_range=3.8):
    """Axes in z units (−z_range..z_range) with ticks labelled mu ± k·sd."""
    ax = Axes(x_range=[-z_range, z_range, 1], y_range=[0, 0.45, 0.1], x_length=x_len, y_length=y_len,
              axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": False, "include_numbers": False},
              y_axis_config={"stroke_opacity": 0, "include_ticks": False})
    labs = VGroup()
    if labels:
        for k in range(-3, 4):
            labs.add(T(_num(mu + k * sd), size, GREY_A).next_to(ax.c2p(k, 0), DOWN, buff=0.15))
    return ax, labs


def bell(ax, color=None, mean=0.0, scale=1.0, stroke_width=4):
    """The normal curve on z-unit axes (optionally shifted/stretched)."""
    lo, hi = ax.x_range[0], ax.x_range[1]
    return ax.plot(lambda x: normal_pdf((x - mean) / scale) / scale, x_range=[lo, hi], color=color or C1,
                   stroke_width=stroke_width)


def t_pdf(x, df):
    """Student's t density."""
    from math import gamma, pi, sqrt
    c = gamma((df + 1) / 2) / (sqrt(df * pi) * gamma(df / 2))
    return c * (1 + x * x / df) ** (-(df + 1) / 2)


def chi2_pdf(x, df):
    """Chi-square density (x > 0)."""
    from math import gamma
    if x <= 0:
        return 0.0
    return x ** (df / 2 - 1) * np.exp(-x / 2) / (2 ** (df / 2) * gamma(df / 2))


# -- diagram helpers (science, computing, economics, social science) --

def box(text, color=None, size=SMALL, width=None, height=None, fill=0.18, text_color=CHALK):
    """A rounded box with a centred label (one or more lines split on \\n)."""
    color = color or C1
    lines = VGroup(*[T(s, size, text_color) for s in str(text).split("\n")]).arrange(DOWN, buff=0.08)
    w = max(width or 0, lines.width + 0.5)
    h = max(height or 0, lines.height + 0.4)
    r = RoundedRectangle(width=w, height=h, corner_radius=0.15, stroke_color=color, stroke_width=3,
                         fill_color=color, fill_opacity=fill)
    lines.move_to(r)
    return VGroup(r, lines)


def link(a, b, color=GREY_A, label=None, size=20, buff=0.1, stroke_width=3):
    """An arrow from mobject a to mobject b, optionally labelled at its middle."""
    ar = Arrow(a.get_center(), b.get_center(), buff=0, color=color, stroke_width=stroke_width,
               max_tip_length_to_length_ratio=0.2, tip_length=0.2)
    # trim to the boxes' edges
    start, end = _edge_point(a, b.get_center()), _edge_point(b, a.get_center())
    ar.put_start_and_end_on(start + (end - start) * 0 + _unit(end - start) * buff,
                            end - _unit(end - start) * buff)
    if label is None:
        return ar
    lab = T(label, size, color).next_to(ar.get_center(), UP, buff=0.08)
    return VGroup(ar, lab)


def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n else v


def _edge_point(mob, toward):
    """Where the line from mob's centre toward a point leaves mob's bounding box."""
    c = mob.get_center()
    d = np.array(toward) - c
    hw, hh = mob.width / 2, mob.height / 2
    if abs(d[0]) < 1e-9 and abs(d[1]) < 1e-9:
        return c
    sx = hw / abs(d[0]) if abs(d[0]) > 1e-9 else np.inf
    sy = hh / abs(d[1]) if abs(d[1]) > 1e-9 else np.inf
    return c + d * min(sx, sy)


def flow(*labels, direction=RIGHT, buff=0.7, color=None, size=SMALL, colors=None, max_width=12.5):
    """Boxes in a row (or column) joined by arrows. Returns (group, boxes, arrows)."""
    boxes = VGroup(*[box(t, (colors[i] if colors else color), size) for i, t in enumerate(labels)])
    boxes.arrange(direction, buff=buff)
    if boxes.width > max_width:
        boxes.scale_to_fit_width(max_width)
    arrows = VGroup(*[link(boxes[i], boxes[i + 1]) for i in range(len(boxes) - 1)])
    return VGroup(boxes, arrows), boxes, arrows


def cycle(labels, radius=2.2, color=None, size=SMALL, colors=None):
    """Boxes round a circle joined clockwise by arrows. Returns (group, boxes, arrows)."""
    n = len(labels)
    boxes = VGroup()
    for i, t in enumerate(labels):
        ang = PI / 2 - i * TAU / n
        b = box(t, (colors[i] if colors else color), size)
        b.move_to(radius * np.array([np.cos(ang) * 1.45, np.sin(ang), 0]))
        boxes.add(b)
    arrows = VGroup(*[link(boxes[i], boxes[(i + 1) % n]) for i in range(n)])
    return VGroup(boxes, arrows), boxes, arrows


def vec(start, end, color=None, label=None, size=24, label_dir=None, stroke_width=6):
    """A force/velocity arrow from start to end with an optional label."""
    ar = Arrow(start, end, buff=0, color=color or C3, stroke_width=stroke_width,
               max_tip_length_to_length_ratio=0.25, max_stroke_width_to_length_ratio=10)
    if label is None:
        return ar
    d = label_dir if label_dir is not None else _perp(np.array(end) - np.array(start))
    lab = T(label, size, color or C3).next_to(ar, d, buff=0.1)
    return VGroup(ar, lab)


def _perp(v):
    v = _unit(np.array(v, dtype=float))
    p = np.array([-v[1], v[0], 0])
    return p if p[1] >= 0 else -p


def block(width=1.4, height=1.0, label="m", color=None, size=28):
    """A labelled crate for mechanics."""
    r = Rectangle(width=width, height=height, stroke_color=color or C1, stroke_width=3,
                  fill_color=color or C1, fill_opacity=0.35)
    return VGroup(r, T(label, size).move_to(r))


def ground(width=10.0, y=-1.5, color=GREY_B):
    """A floor line with hatching."""
    line = Line(LEFT * width / 2, RIGHT * width / 2, color=color, stroke_width=3).shift(UP * y)
    hatch = VGroup(*[Line(ORIGIN, DL * 0.25, color=color, stroke_width=2).move_to(
        line.point_from_proportion(i / 24) + DOWN * 0.12) for i in range(1, 24)])
    return VGroup(line, hatch)


def spring(start, end, coils=8, width=0.3, color=GREY_A):
    """A zig-zag spring between two points."""
    start, end = np.array(start, dtype=float), np.array(end, dtype=float)
    d = end - start
    p = _perp(d) if abs(d[0]) > 1e-9 or abs(d[1]) > 1e-9 else UP
    pts = [start, start + d * 0.1]
    for i in range(coils * 2):
        f = 0.1 + 0.8 * (i + 0.5) / (coils * 2)
        pts.append(start + d * f + p * width * (1 if i % 2 == 0 else -1))
    pts += [start + d * 0.9, end]
    return VMobject(color=color, stroke_width=3).set_points_as_corners(pts)


def atom(symbol, color=None, radius=0.4, size=None, charge=None):
    """A ball with its element symbol (and an optional charge like '+' or '2−')."""
    c = Circle(radius=radius, color=color or C1, stroke_width=3).set_fill(color or C1, 0.45)
    lab = T(symbol, size or int(radius * 70), CHALK).move_to(c)
    g = VGroup(c, lab)
    if charge:
        g.add(T(charge, int((size or radius * 70) * 0.7), HI).next_to(c, UR, buff=-0.05))
    return g


def code(lines, size=24, color=CHALK, highlight=None):
    """Monospace code lines on a slightly darker panel. ``highlight`` is a
    set of line indexes drawn in the highlight colour."""
    hl = set(highlight or ())
    txt = VGroup(*[Text(s if s.strip() else ".", font="monospace", font_size=size,
                        color=(HI if i in hl else color)).set_opacity(1 if s.strip() else 0)
                   for i, s in enumerate(lines)])
    txt.arrange(DOWN, aligned_edge=LEFT, buff=0.12)
    bg = SurroundingRectangle(txt, buff=0.25, color=GREY_D, stroke_width=2, fill_color=BLACK, fill_opacity=0.25,
                              corner_radius=0.1)
    return VGroup(bg, txt)


def grid_table(rows, size=24, col_width=None, row_height=0.6, header_color=None, color=GREY_B):
    """A table of Text cells (first row as header). Returns (group, cells) with
    cells[r][c] the Text in row r, column c."""
    ncols = max(len(r) for r in rows)
    cells = [[T(str(v), size, (header_color or HI) if ri == 0 else CHALK) for v in r] for ri, r in enumerate(rows)]
    widths = [max(cells[r][c].width for r in range(len(rows)) if c < len(cells[r])) + 0.4 for c in range(ncols)]
    if col_width:
        widths = [max(w, col_width) for w in widths]
    g, lines = VGroup(), VGroup()
    total_w, total_h = sum(widths), row_height * len(rows)
    x0, y0 = -total_w / 2, total_h / 2
    for ri, r in enumerate(cells):
        x = x0
        for ci, cell in enumerate(r):
            cell.move_to([x + widths[ci] / 2, y0 - row_height * (ri + 0.5), 0])
            x += widths[ci]
            g.add(cell)
    for ri in range(len(rows) + 1):
        lines.add(Line([x0, y0 - ri * row_height, 0], [x0 + total_w, y0 - ri * row_height, 0], color=color, stroke_width=2))
    x = x0
    for w in [0] + widths:
        x += w
        lines.add(Line([x, y0, 0], [x, y0 - total_h, 0], color=color, stroke_width=2))
    return VGroup(lines, g), cells


def econ_axes(x_label="Quantity", y_label="Price", x_len=6.0, y_len=4.5, size=22):
    """Blank first-quadrant axes (0..10 both ways) for economics graphs."""
    ax = Axes(x_range=[0, 10, 1], y_range=[0, 10, 1], x_length=x_len, y_length=y_len,
              axis_config={"color": GREY_B, "stroke_width": 2, "include_tip": True, "tip_length": 0.18,
                           "include_ticks": False, "include_numbers": False})
    xl = T(x_label, size, GREY_A).next_to(ax.x_axis.get_end(), DOWN, buff=0.2).shift(LEFT * 0.3)
    yl = T(y_label, size, GREY_A).next_to(ax.y_axis.get_end(), UP, buff=0.12)
    return ax, VGroup(xl, yl)


def line_on(ax, p, q, color=None, label=None, size=24, stroke_width=4, label_end=True):
    """A straight line between two data points on ``ax`` with an end label."""
    ln = Line(ax.c2p(*p), ax.c2p(*q), color=color or C1, stroke_width=stroke_width)
    if label is None:
        return ln
    lab = T(label, size, color or C1).next_to(ln.get_end() if label_end else ln.get_start(), RIGHT, buff=0.1)
    return VGroup(ln, lab)


def dashed_to_axes(ax, x, y, color=GREY_A):
    """Dashed guides from a point down to the x-axis and across to the y-axis."""
    p = ax.c2p(x, y)
    return VGroup(DashedLine(p, ax.c2p(x, 0), color=color, stroke_width=2),
                  DashedLine(p, ax.c2p(0, y), color=color, stroke_width=2))


def fit_width(mob, width=12.5):
    """Shrink a mobject to fit the board width (never grows it)."""
    if mob.width > width:
        mob.scale_to_fit_width(width)
    return mob
