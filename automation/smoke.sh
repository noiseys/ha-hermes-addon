#!/usr/bin/env bash
set -euo pipefail
tag=$1
docker build --pull -t hermes-check ./hermes
opts=$(mktemp -d)
trap 'docker rm -f hermes-test >/dev/null 2>&1 || true; rm -f "$opts/options.json"; rmdir "$opts"' EXIT
printf '{"remote_access":{"public_url":"https://example.invalid:9119","username":"probe","password":"%s"}}' "$(openssl rand -hex 24)" > "$opts/options.json"
docker run -d --name hermes-test -v "$opts/options.json:/data/options.json:ro" hermes-check
probe() {
  docker exec hermes-test /opt/hermes/.venv/bin/python -c '
import json, sys, urllib.request
with urllib.request.urlopen("http://127.0.0.1:8099/api/health", timeout=4) as r:
    h = json.load(r)
if not (h["ok"] and h["auth_required"] and h["version"] == sys.argv[1]):
    sys.exit(1)
' "${tag#v}" && docker exec hermes-test /command/s6-svstat -o up /run/hermes-service/gateway-default | grep -qx true
}
for attempt in {1..60}; do
  if probe 2>/dev/null; then
    sleep 10
    probe
    docker logs hermes-test > "$RUNNER_TEMP/startup.log" 2>&1
    if grep -Fq 's6-envdir: fatal:' "$RUNNER_TEMP/startup.log"; then exit 1; fi
    echo "Gateway and authenticated dashboard passed: $tag"
    exit 0
  fi
  sleep 3
done
echo 'Dashboard or gateway did not become healthy' >&2
exit 1
