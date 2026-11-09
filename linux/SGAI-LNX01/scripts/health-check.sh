#!/usr/bin/env bash
set -o pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); source "$base_dir/scripts/common.sh"
json=false; case "${1:-}" in --json) json=true;; --help|-h) usage "$0 [--json]"; exit 0;; '') ;; *) die 'Bilinmeyen seçenek';; esac
available=$(free -m 2>/dev/null | awk '/^Mem:/{print $7}'); available=${available:-0}; disk=$(df -P / 2>/dev/null | awk 'NR==2{gsub(/%/,"",$5);print $5}'); disk=${disk:-100}; load=$(awk '{print $1}' /proc/loadavg 2>/dev/null || printf unknown)
interfaces=$(ip -brief link 2>/dev/null | awk '$2=="UP"{n++} END{print n+0}'); interfaces=${interfaces:-0}; dns=skipped
if has_command getent && [[ -r /etc/resolv.conf ]] && grep -q '^nameserver' /etc/resolv.conf; then getent hosts example.com >/dev/null 2>&1 && dns=ok || dns=failed; fi
status=0; (( available < 512 )) && status=1; (( disk > 90 )) && status=1; [[ $interfaces == 0 ]] && status=1
if $json; then printf '{"server":"SGAI-LNX01","memory_available_mb":%s,"disk_used_percent":%s,"load":"%s","interfaces_up":%s,"dns":"%s","status":"%s"}\n' "$available" "$disk" "$load" "$interfaces" "$dns" "$([[ $status == 0 ]] && echo ok || echo warning)"; else printf 'SGAI-LNX01 health: memory=%sMiB disk=%s%% load=%s interfaces=%s dns=%s\n' "$available" "$disk" "$load" "$interfaces" "$dns"; fi
exit "$status"
