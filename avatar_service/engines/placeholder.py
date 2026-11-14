"""A stand-in engine with no model and no GPU: the photo with a mouth
that opens with the loudness of the audio. For developing and testing the
pipeline (sync, barge-in, the board) without the GPU machine."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from ..protocol import MODEL_FRAME


class PlaceholderEngine:
    def open(self, face_path, on_frame) -> None:
        img = Image.open(face_path).convert("RGB")
        img.thumbnail((384, 384))
        self._img = img
        self._on_frame = on_frame
        self._n = 0

    def feed(self, audio: np.ndarray) -> None:
        for i in range(len(audio) // MODEL_FRAME):
            a = audio[i * MODEL_FRAME : (i + 1) * MODEL_FRAME]
            rms = float(np.sqrt(np.mean(a * a))) if len(a) else 0.0
            self._on_frame(self._draw(min(1.0, rms * 9)))
            self._n += 1

    def _draw(self, mouth: float) -> np.ndarray:
        w, h = self._img.size
        bob = int(round(2 * math.sin(self._n / 25 * 2 * math.pi / 4)))  # breathing
        img = Image.new("RGB", (w, h))
        img.paste(self._img, (0, bob))
        d = ImageDraw.Draw(img)
        cx, cy = w / 2, h * 0.72 + bob
        rx, ry = w * 0.09, 2 + mouth * h * 0.06
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(60, 20, 30))
        return np.asarray(img)

    def close(self) -> None:
        pass
