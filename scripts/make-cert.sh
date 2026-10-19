#!/usr/bin/env bash
# Makes a local HTTPS certificate so an iPad or phone on the same Wi-Fi
# can use the mic and camera (browsers only allow them over HTTPS).
# Needs mkcert: https://github.com/FiloSottile/mkcert
#   macOS: brew install mkcert    Windows: choco install mkcert
# Writes certs/mytutor.pem + certs/mytutor-key.pem for this computer's
# names and LAN address, then prints the .env lines to add.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v mkcert >/dev/null; then
  echo "mkcert is not installed: https://github.com/FiloSottile/mkcert#installation" >&2
  exit 1
fi

ip="${1:-}"
if [ -z "$ip" ]; then
  ip="$(python3 -c 'import socket; s=socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("10.255.255.255", 1)); print(s.getsockname()[0])' 2>/dev/null || true)"
fi
host="$(hostname)"

mkcert -install
mkdir -p certs
mkcert -cert-file certs/mytutor.pem -key-file certs/mytutor-key.pem \
  localhost 127.0.0.1 "$host" "${host%.local}.local" ${ip:+"$ip"}

cat <<MSG

Done. Add these to .env:
  SSL_CERTFILE=certs/mytutor.pem
  SSL_KEYFILE=certs/mytutor-key.pem

Then trust the certificate on the iPad (once):
  1. AirDrop or email this file to the iPad: $(mkcert -CAROOT)/rootCA.pem
  2. Settings > General > VPN & Device Management: install the profile.
  3. Settings > General > About > Certificate Trust Settings: turn on full trust for "mkcert".
Open https://${ip:-<this-computer-ip>}:${PORT:-3000} on the iPad.
MSG
