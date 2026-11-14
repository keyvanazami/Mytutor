#!/bin/bash
# One-time install of the Ditto talking-head model on the GPU machine
# (Ubuntu / WSL2 with an NVIDIA GPU and miniconda in ~/miniconda3).
# Everything goes under ~/avatar; safe to run again.
set -euo pipefail
CONDA=~/miniconda3/bin/conda
ROOT=~/avatar
mkdir -p "$ROOT" && cd "$ROOT"

[ -d ditto-talkinghead ] || git clone --depth 1 https://github.com/antgroup/ditto-talkinghead

if ! $CONDA env list | grep -q '^ditto '; then
  $CONDA create -y -n ditto python=3.10
fi
PY="$HOME/miniconda3/envs/ditto/bin/python"
$PY -m pip install --upgrade pip
# torch 2.3 ships cuDNN 8, which TensorRT 8.6 needs (newer torch has cuDNN 9).
$PY -m pip install torch==2.3.1 torchvision==0.18.1 torchaudio==2.3.1 --index-url https://download.pytorch.org/whl/cu121
# The plain `tensorrt` package fails to build; its two halves install fine.
$PY -m pip install tensorrt_libs==8.6.1 tensorrt_bindings==8.6.1 --extra-index-url https://pypi.nvidia.com
$PY -m pip install librosa tqdm filetype imageio opencv_python_headless \
  scikit-image cython cuda-python==12.6.0 imageio-ffmpeg colored polygraphy numpy==2.0.1 \
  onnxruntime-gpu huggingface_hub \
  fastapi "uvicorn[standard]" pillow

SP=$($PY -c "import site; print(site.getsitepackages()[0])")
cat > "$SP/tensorrt.py" <<'SHIM'
# Stands in for the `tensorrt` meta package (written by setup_ditto.sh):
# loads cuDNN 8 and the TensorRT libraries, then re-exports the bindings.
import ctypes, glob, os, site
import tensorrt_libs
for _d in site.getsitepackages():
    for _so in sorted(glob.glob(os.path.join(_d, "nvidia", "cudnn", "lib", "libcudnn*.so.8"))):
        ctypes.CDLL(_so, mode=ctypes.RTLD_GLOBAL)
_p = tensorrt_libs.__path__[0]
for _n in ("libnvinfer.so.8", "libnvinfer_plugin.so.8", "libnvonnxparser.so.8", "libnvparsers.so.8"):
    ctypes.CDLL(os.path.join(_p, _n), mode=ctypes.RTLD_GLOBAL)
from tensorrt_bindings import *  # noqa: F401,F403
from tensorrt_bindings import __version__  # noqa: F401
SHIM

cd ditto-talkinghead
$PY - <<'PYEOF'
from huggingface_hub import snapshot_download
snapshot_download("digital-avatar/ditto-talkinghead", local_dir="checkpoints")
PYEOF

# Engines for this exact GPU (the shipped ones are built to run on any
# recent card). About half an hour, once.
if [ ! -f checkpoints/ditto_trt_native/warp_network_fp16.engine ]; then
  sed 's/if cap\[0\] >= 8:/if False:  # native engines for this GPU/' scripts/cvt_onnx_to_trt.py > scripts/cvt_native.py
  mkdir -p checkpoints/ditto_trt_native
  PATH="$HOME/miniconda3/envs/ditto/bin:$PATH" $PY scripts/cvt_native.py \
    --onnx_dir checkpoints/ditto_onnx --trt_dir checkpoints/ditto_trt_native
fi
ls checkpoints checkpoints/*
echo SETUP_DONE
