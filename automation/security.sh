#!/usr/bin/env bash
set -euo pipefail
bin=$(mktemp -d "${RUNNER_TEMP:?}/hermes-scan.XXXXXXXX")
trap 'rm -rf -- "$bin"' EXIT

install_tool() {
  local name=$1 digest=$2 url=$3
  curl --proto '=https' --proto-redir '=https' --fail --silent --show-error --location \
    --max-time 180 --retry 3 --output "$bin/archive" "$url"
  printf '%s  %s\n' "$digest" "$bin/archive" | sha256sum --check -
  tar -xzf "$bin/archive" -C "$bin" "$name"
}

case ${1:-} in
  repository)
    install_tool gitleaks 551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb \
      https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz
    install_tool zizmor 3e6a301c7a820a2501915f5a9de8c0486da82bdec7965f068477538a98743d43 \
      https://github.com/zizmorcore/zizmor/releases/download/v1.33.1/zizmor-x86_64-unknown-linux-gnu.tar.gz
    "$bin/gitleaks" git --redact=100 --log-opts='--all' --no-banner .
    "$bin/gitleaks" dir --redact=100 --no-banner .
    "$bin/zizmor" --offline --min-severity medium .github/workflows
    ;;
  image)
    install_tool trivy c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6 \
      https://github.com/aquasecurity/trivy/releases/download/v0.77.0/trivy_0.77.0_Linux-64bit.tar.gz
    scan=("$bin/trivy" image --image-src docker --no-progress --timeout 12m --scanners vuln)
    "${scan[@]}" --format cyclonedx --output "$RUNNER_TEMP/hermes.cdx.json" hermes-check
    "${scan[@]}" --skip-db-update --severity HIGH,CRITICAL hermes-check
    "${scan[@]}" --skip-db-update --severity CRITICAL --ignore-unfixed --exit-code 1 hermes-check
    ;;
  *) exit 2 ;;
esac
