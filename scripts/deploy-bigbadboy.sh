#!/bin/bash
# Copies this checkout's code to the main machine (bigbadboy, Windows) and
# the avatar service to its WSL. Only code: .env, certs, learner data and
# faces on that machine are left alone.
#   MYTUTOR_SSH  ssh target          (default o@bigbadboy)
#   MYTUTOR_DIR  folder on it        (default C:\Users\o\mytutor)
# Then restart the app there:  scripts/bigbadboy.sh restart
set -euo pipefail
cd "$(dirname "$0")/.."
SSH=${MYTUTOR_SSH:-o@bigbadboy}
DIR=${MYTUTOR_DIR:-'C:\Users\o\mytutor'}
git ls-files -co --exclude-standard -z | grep -zv '^hardware/' \
  | COPYFILE_DISABLE=1 tar czf - --no-xattrs --null -T - \
  | ssh -o BatchMode=yes "$SSH" "(if not exist \"$DIR\" mkdir \"$DIR\") & tar -xzf - -C \"$DIR\" && echo deployed to $DIR"
AVATAR_SSH=$SSH scripts/avatar-deploy.sh
