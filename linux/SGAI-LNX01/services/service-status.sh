#!/usr/bin/env bash
set -o pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); source "$base_dir/scripts/common.sh"
case "${1:-}" in --help|-h) usage "$0 [UNIT]"; exit 0;; esac
unit=${1:-}
printf 'SGAI-LNX01 Service Status (read-only)\n'; is_wsl && echo 'WSL2: yes' || echo 'WSL2: no'
pid1=$(ps -p 1 -o comm= 2>/dev/null || true); echo "PID 1: ${pid1:-unavailable}"
if has_command systemctl && [[ $pid1 == systemd ]]; then
 echo "systemctl: functional ($(systemctl is-system-running 2>&1 || true))"
 [[ -n $unit ]] && systemctl status --no-pager "$unit" 2>&1 || true
else echo 'systemctl: unavailable or systemd is not PID 1'; fi
echo 'No service was started, stopped, enabled, or modified.'
