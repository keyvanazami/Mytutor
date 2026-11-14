"""Ditto (antgroup/ditto-talkinghead) as an endless stream.

Ditto's online pipeline is a chain of worker threads that ends in a video
writer; here the writer is swapped for a callback, and audio is pushed in
as it arrives instead of read from a wav file. Needs the repo and its
checkpoints on this machine (setup_ditto.sh):

  DITTO_ROOT  the ditto-talkinghead checkout    (default ~/avatar/ditto-talkinghead)
  DITTO_DATA  model dir under checkpoints/      (default ditto_trt_native if built,
              else ditto_trt_Ampere_Plus)
  DITTO_CFG   config under checkpoints/ditto_cfg (default v0.4_hubert_cfg_trt_online.pkl)
  DITTO_MAX_SIZE  longest side of the picture, px (default 512)
  DITTO_FAST_TRT  0 = leave Ditto's GPU buffer handling as shipped (trt_fast.py)
  DITTO_STEPS     diffusion steps per motion clip (default: the config's)
  DITTO_OVERLAP   frames of each 80-frame motion clip that overlap the last
                  one (default 75; the config's own is 70 = more delay, less GPU)
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import numpy as np

from ..protocol import MODEL_FRAME

CHUNK = (3, 5, 2)  # frames of past, new and future audio per feature step
STEP = CHUNK[1] * MODEL_FRAME  # 3200 samples
WINDOW = sum(CHUNK) * MODEL_FRAME + 80  # 6480 samples


class DittoEngine:
    def __init__(self) -> None:
        root = Path(os.environ.get("DITTO_ROOT", "~/avatar/ditto-talkinghead")).expanduser()
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        os.chdir(root)  # the SDK resolves some paths from its checkout
        if os.environ.get("DITTO_FAST_TRT", "1") != "0":
            from core.utils import tensorrt_utils  # type: ignore

            from .trt_fast import patch

            patch(tensorrt_utils)
        from stream_pipeline_online import StreamSDK  # type: ignore

        ckpt = root / "checkpoints"
        # Engines built on this GPU (setup_ditto.sh) if there, else the shipped ones.
        native = ckpt / "ditto_trt_native" / "warp_network_fp16.engine"
        data = ckpt / os.environ.get("DITTO_DATA", "ditto_trt_native" if native.exists() else "ditto_trt_Ampere_Plus")
        cfg = ckpt / "ditto_cfg" / os.environ.get("DITTO_CFG", "v0.4_hubert_cfg_trt_online.pkl")
        self._sdk = StreamSDK(str(cfg), str(data))
        self._open = False
        self._tmp = tempfile.mkdtemp(prefix="ditto-")

    def open(self, face_path, on_frame) -> None:
        if self._open:
            self.close()
        sdk = self._sdk
        kwargs = {"online_mode": True, "max_size": int(os.environ.get("DITTO_MAX_SIZE", "512"))}
        if os.environ.get("DITTO_STEPS"):
            kwargs["sampling_timesteps"] = int(os.environ["DITTO_STEPS"])
        # 75 of 80: motion is made 5 frames (200 ms) at a time, not the
        # config's 10, which halves the delay; a 4090 has room for it.
        kwargs["overlap_v2"] = int(os.environ.get("DITTO_OVERLAP", "75"))
        sdk.setup(str(face_path), os.path.join(self._tmp, "out.mp4"), **kwargs)
        # Frames go to the callback, not to an mp4.
        try:
            sdk.writer.close()
        except Exception:  # noqa: BLE001
            pass
        sdk.writer = lambda img, fmt="rgb": on_frame(img if fmt == "rgb" else img[..., ::-1])
        # The feature model looks 3 frames back; start with that much silence.
        self._buf = np.zeros(CHUNK[0] * MODEL_FRAME, dtype=np.float32)
        self._open = True

    def feed(self, audio: np.ndarray) -> None:
        sdk = self._sdk
        if sdk.worker_exception is not None:
            raise sdk.worker_exception
        self._buf = np.concatenate([self._buf, audio.astype(np.float32)])
        # Each step needs 2 frames (+80 samples) of audio past its own 5.
        while len(self._buf) >= WINDOW:
            sdk.run_chunk(self._buf[:WINDOW], CHUNK)
            self._buf = self._buf[STEP:]

    def close(self) -> None:
        if not self._open:
            return
        self._open = False
        try:
            self._sdk.stop_event.set()  # stop now, don't render what is queued
            for t in self._sdk.thread_list:
                t.join(timeout=5)
        except Exception:  # noqa: BLE001
            pass
