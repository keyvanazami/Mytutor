"""Draws the eval scenarios' page photos (evals/pages/*.jpg): lines of
"handwriting" on ruled paper, a little crooked, like a page under the
camera after the browser has straightened it.

Needs Pillow, which the server does not (``pip install pillow``). The
JPEGs are committed, so this only runs when you add or change a page:

    python -m evals.make_pages            # redraw every page below
    python -m evals.make_pages linear-2   # just one

To add a page, add an entry to PAGES: name -> lines of writing. A real
photo works too: put any JPEG in evals/pages/ (or point a scenario at
data/captures/<id>/photo-001.jpg) and skip this script.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

PAGES_DIR = Path(__file__).parent / "pages"

PAGES: dict[str, list[str]] = {
    "linear-1": ["Solve for x:", "3x + 5 = 20"],
    "linear-2": ["Solve for x:", "3x + 5 = 20", "3x = 25"],
    "linear-3": ["Solve for x:", "3x + 5 = 20", "3x = 15"],
    "deriv-1": ["f(x) = 4x³ − 5x + 7", "f'(x) = 12x² − 5x"],
    "deriv-2": ["f(x) = 4x³ − 5x + 7", "f'(x) = 12x² − 5"],
    "fractions-1": ["1/3 + 1/4 = ?", "= 2/7"],
    "slope-1": ["Find the slope of the line", "through (1, 2) and (4, 8)."],
}

FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf",
    "/System/Library/Fonts/Noteworthy.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _font(size: int):
    from PIL import ImageFont

    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_page(lines: list[str], seed: int = 0):
    from PIL import Image, ImageDraw

    rnd = random.Random(seed)
    w, h = 1024, 1320
    img = Image.new("RGB", (w, h), (246, 246, 240))
    d = ImageDraw.Draw(img)
    for y in range(150, h, 48):  # ruled lines
        d.line([(0, y), (w, y)], fill=(170, 200, 225), width=2)
    d.line([(120, 0), (120, h)], fill=(225, 140, 140), width=2)  # margin
    font = _font(54)
    y = 182
    for line in lines:
        x = 170 + rnd.randint(-8, 8)
        for ch in line:
            d.text((x, y + rnd.randint(-3, 3)), ch, font=font, fill=(35, 40, 70))
            x += d.textlength(ch, font=font) + rnd.uniform(-1.5, 2.5)
        y += 96
    return img.rotate(rnd.uniform(-1.5, 1.5), fillcolor=(246, 246, 240), resample=3)


def main(names: list[str]) -> None:
    PAGES_DIR.mkdir(exist_ok=True)
    for i, (name, lines) in enumerate(PAGES.items()):
        if names and name not in names:
            continue
        path = PAGES_DIR / f"{name}.jpg"
        draw_page(lines, seed=i).save(path, quality=80)
        print(f"wrote {path} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main(sys.argv[1:])
