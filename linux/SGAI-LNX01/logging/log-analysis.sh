#!/usr/bin/env bash
set -o pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); source "$base_dir/scripts/common.sh"
since=${1:-}; [[ $since == --help || $since == -h ]] && { usage "$0 [journalctl --since expression]"; exit 0; }
printf 'SGAI-LNX01 Log Analysis (read-only)\n'; findings=0
if has_command journalctl; then echo 'journalctl available'; [[ -n $since ]] && journalctl --since "$since" -p warning..alert --no-pager -n 30 2>&1 || journalctl -p warning..alert --no-pager -n 30 2>&1 || true; else warn 'journalctl unavailable'; fi
for f in /var/log/syslog /var/log/auth.log; do if [[ -r $f ]]; then echo "Recent warnings in $f"; grep -Ei 'error|fail|warn|denied' "$f" 2>/dev/null | tail -n 20 || true; ((findings+=1)); else echo "Unavailable/unreadable: $f"; fi; done
if has_command dmesg; then echo 'Recent kernel warnings (may be permission-restricted):'; dmesg --level=err,warn 2>/dev/null | tail -n 20 || true; fi
echo "Summary: $findings readable traditional log file(s); output may be restricted by system policy."
