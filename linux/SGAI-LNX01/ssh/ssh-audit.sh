#!/usr/bin/env bash
set -o pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); source "$base_dir/scripts/common.sh"
case "${1:-}" in --help|-h) usage "$0"; exit 0;; '') ;; *) die 'Bilinmeyen seçenek';; esac
printf 'SGAI-LNX01 SSH Audit (read-only; private keys are never read)\n'
has_command ssh && { echo "Client: installed ($(ssh -V 2>&1))"; } || echo 'Client: absent'
has_command sshd && { echo 'Server binary: installed'; } || echo 'Server binary: absent'
if [[ -r /etc/ssh/sshd_config ]]; then
 echo 'Server configuration: readable'; grep -E '^[[:space:]]*(Port|PermitRootLogin|PasswordAuthentication|PubkeyAuthentication)[[:space:]]+' /etc/ssh/sshd_config || true
else echo 'Server configuration: absent or unreadable'; fi
if has_command ss; then echo 'Listening SSH sockets:'; ss -ltn 2>/dev/null | awk 'NR==1 || /:22([[:space:]]|$)/' || true; fi
if has_command systemctl && [[ $(ps -p 1 -o comm= 2>/dev/null) == systemd ]]; then systemctl is-active ssh 2>/dev/null || systemctl is-active sshd 2>/dev/null || true; else echo 'Service status: not applicable (no functional systemd)'; fi
