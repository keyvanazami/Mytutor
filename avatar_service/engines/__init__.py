"""Lip-sync engines. Each one is an endless 25 fps stream:

    engine.open(face_path, on_frame)   on_frame(rgb uint8 HxWx3), any thread
    engine.feed(audio)                 float32 16 kHz, whole 640-sample frames
    engine.close()

and makes exactly one frame per 640 samples fed, in order.
"""
from __future__ import annotations


def make_engine(name: str):
    if name == "ditto":
        from .ditto import DittoEngine

        return DittoEngine()
    if name == "placeholder":
        from .placeholder import PlaceholderEngine

        return PlaceholderEngine()
    raise ValueError(f"unknown engine {name!r}")
