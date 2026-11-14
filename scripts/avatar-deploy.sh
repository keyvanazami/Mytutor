#!/bin/bash
# Copies avatar_service/ (and its tests) from this checkout to the GPU
# machine. Faces already there are kept; photos are never copied from here.
#   AVATAR_SSH   ssh target of the GPU machine      (default o@bigbadboy)
#   AVATAR_WSL   WSL distro on it, empty for Linux  (default Ubuntu)
set -euo pipefail
cd "$(dirname "$0")/.."
SSH=${AVATAR_SSH:-o@bigbadboy}
WSL=${AVATAR_WSL-Ubuntu}
REMOTE='mkdir -p ~/avatar/service && tar xzf - -C ~/avatar/service && mkdir -p ~/avatar/service/avatar_service/faces && echo deployed to ~/avatar/service'
if [ -n "$WSL" ]; then REMOTE="wsl -d $WSL -- bash -lc \"$REMOTE\""; fi
COPYFILE_DISABLE=1 tar czf - --no-xattrs --exclude '__pycache__' --exclude 'avatar_service/faces/*' \
  avatar_service tests/python/test_avatar_stream.py | ssh -o BatchMode=yes "$SSH" "$REMOTE"
