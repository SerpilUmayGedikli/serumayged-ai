#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
set +e; output=$(bash "$root/scripts/health-check.sh" --json); code=$?; set -e
python3 -c 'import json,sys; assert json.load(sys.stdin)["server"] == "SGAI-LNX01"' <<<"$output"
[[ $code == 0 || $code == 1 ]]
service_output=$(bash "$root/services/service-status.sh")
grep -q 'PID 1:' <<<"$service_output"
ssh_output=$(bash "$root/ssh/ssh-audit.sh")
grep -q 'Client:' <<<"$ssh_output"
if ! command -v sshd >/dev/null 2>&1; then grep -q 'Server binary: absent' <<<"$ssh_output"; fi
echo "PASS health (status=$code; warning is an allowed non-destructive result)"
