#!/usr/bin/env bash
# Test the shipped Caddy example against a running local API on port 8000.
set -euo pipefail
: "${EINKXT_API_KEY:?EINKXT_API_KEY is required}"
VERSION="${1:?Pass the candidate version}"
BUNDLE="${2:?Pass the extracted server bundle directory}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"
NAME="einkxt-https-smoke-${GITHUB_RUN_ID:-local}-$$"
cleanup() {
  status=$?
  if [[ "$status" -ne 0 ]]; then docker logs "$NAME" >&2 || true; fi
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  rm -rf "$WORK"
  exit "$status"
}
trap cleanup EXIT
# Exercise the distributed reverse-proxy example with a local CA.
printf '{\n    auto_https disable_redirects\n}\n' > "$WORK/Caddyfile"
sed 's/^converter\.example\.com {/https:\/\/localhost:18443 {\n    bind 127.0.0.1\n    tls internal/' \
  "$BUNDLE/Caddyfile.example" >> "$WORK/Caddyfile"
grep -q 'reverse_proxy 127.0.0.1:8000' "$WORK/Caddyfile"
docker run -d --name "$NAME" --network host \
  -v "$WORK/Caddyfile:/etc/caddy/Caddyfile:ro" caddy:2.10.2 >/dev/null
ready=0
for attempt in $(seq 1 60); do
  if docker cp "$NAME:/data/caddy/pki/authorities/local/root.crt" "$WORK/root.crt" >/dev/null 2>&1 &&
     curl -fsS --noproxy localhost --cacert "$WORK/root.crt" -H "X-API-Key: $EINKXT_API_KEY" \
       https://localhost:18443/api/health >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 2
done
[[ "$ready" == 1 ]]
SSL_CERT_FILE="$WORK/root.crt" NO_PROXY=localhost,127.0.0.1 \
  python "$ROOT/tools/smoke_api_http.py" --url https://localhost:18443 --version "$VERSION"
