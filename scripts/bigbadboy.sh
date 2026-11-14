#!/bin/bash
# Controls the app on the main machine (bigbadboy) from the Mac.
#   scripts/bigbadboy.sh start | stop | restart | status | logs [server|avatar]
#   MYTUTOR_SSH (default o@bigbadboy), MYTUTOR_DIR (default C:\Users\o\mytutor)
set -euo pipefail
SSH=${MYTUTOR_SSH:-o@bigbadboy}
DIR=${MYTUTOR_DIR:-'C:\Users\o\mytutor'}
run() { ssh -o BatchMode=yes "$SSH" "$1" 2>&1 | grep -av 'post-quantum\|store now\|may need to be upgraded' | tr -d '\r'; }
ps1() { run "powershell -NoProfile -ExecutionPolicy Bypass -File \"$DIR\\scripts\\bigbadboy\\$1\""; }
case "${1:-status}" in
  start) run 'schtasks /run /tn MyTutor' ;;
  stop) ps1 stop.ps1; run 'schtasks /end /tn MyTutor' >/dev/null || true ;;
  restart) "$0" stop; "$0" start ;;
  status)
    run 'schtasks /query /tn MyTutor /fo list' | grep -i 'status' || echo 'task MyTutor is not installed'
    run "curl -sk --max-time 5 https://127.0.0.1:8888/healthz & echo. & curl -s --max-time 5 http://127.0.0.1:8890/healthz" ;;
  logs) run "powershell -NoProfile -Command \"Get-Content -Tail 40 '$DIR\\data\\${2:-server}.log'\"" ;;
  *) sed -n 2,4p "$0"; exit 1 ;;
esac
