#!/bin/bash
# Starts the avatar service on the GPU machine and tunnels it to this Mac
# (http://127.0.0.1:8890), all inside one ssh session: Ctrl-C stops both.
# Nothing is opened on the network, so no firewall changes are needed.
# The tutor backend finds it through AVATAR_URL (python_backend/avatar_proxy.py).
#   AVATAR_SSH, AVATAR_WSL  as in avatar-deploy.sh
#   AVATAR_ENGINE           ditto (default) or placeholder
set -euo pipefail
SSH=${AVATAR_SSH:-o@bigbadboy}
WSL=${AVATAR_WSL-Ubuntu}
PORT=${AVATAR_PORT:-8890}
RUN="cd ~/avatar/service && AVATAR_ENGINE=${AVATAR_ENGINE:-ditto} AVATAR_PORT=$PORT exec ~/miniconda3/envs/ditto/bin/python -m avatar_service"
if [ -n "$WSL" ]; then RUN="wsl -d $WSL -- bash -lc \"$RUN\""; fi
exec ssh -o BatchMode=yes -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
  -L "$PORT:127.0.0.1:$PORT" "$SSH" "$RUN"
