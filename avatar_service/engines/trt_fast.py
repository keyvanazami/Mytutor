"""Two fixes to how Ditto drives TensorRT, applied from outside its code.

1. As shipped, every inference frees and re-allocates all of a model's GPU
   buffers (TRTWrapper.setup). The input shapes never change while
   streaming, so the buffers are allocated once.
2. Ditto's pipeline stages are threads that all run inference at the same
   time on the one GPU. Interleaved like that each model runs about five
   times slower than alone (decoder 5 ms alone, 27 ms in the pipeline on a
   4090 under WSL2). With DITTO_GPU_LOCK (default on) one inference runs at
   a time.
"""
from __future__ import annotations

import os
import threading

import numpy as np

_gpu = threading.Lock()


def patch(trt_utils) -> None:
    """trt_utils: Ditto's core.utils.tensorrt_utils module."""
    wrapper = trt_utils.TRTWrapper
    if getattr(wrapper, "_fast", False):
        return
    trt = trt_utils.trt
    slow_setup = wrapper.setup

    def setup(self, input_data: dict = {}) -> None:
        key = tuple((name, data.shape, data.dtype.str) for name, data in input_data.items())
        if getattr(self, "_fast_key", None) != key:
            slow_setup(self, input_data)
            # Only the plain case is kept: fixed-shape outputs, all on the GPU.
            plain = not self.output_allocator_map and all(
                self.engine.get_tensor_location(n) == trt.TensorLocation.DEVICE for n in self.tensor_name_list
            )
            self._fast_key = key if plain else None
            return
        for name in self.tensor_name_list:
            if self.engine.get_tensor_mode(name) == trt.TensorIOMode.OUTPUT:
                # A fresh host array per call, as before: callers may keep it.
                self.buffer[name][0] = np.empty_like(self.buffer[name][0])
        for name, data in input_data.items():
            self.buffer[name][0] = np.ascontiguousarray(data)

    wrapper.setup = setup
    if os.environ.get("DITTO_GPU_LOCK", "1") != "0":
        slow_infer = wrapper.infer

        def infer(self, stream=0) -> None:
            with _gpu:
                slow_infer(self, stream)

        wrapper.infer = infer
    wrapper._fast = True
