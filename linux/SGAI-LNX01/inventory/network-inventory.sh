#!/usr/bin/env bash
set -o pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); source "$base_dir/scripts/common.sh"
case "${1:-}" in --help|-h) usage "$0"; exit 0 ;; '') ;; *) die "Bilinmeyen seçenek: $1";; esac
printf 'SERUMAYGED AI – SGAI-LNX01 Network Inventory (passive; no scanning)\n\nInterfaces and addresses\n'
has_command ip && ip -brief address || warn 'ip unavailable'
printf '\nRouting table\n'; has_command ip && ip route || warn 'ip unavailable'
printf '\nDNS configuration\n'; [[ -r /etc/resolv.conf ]] && sed -n '/^nameserver/p;/^search/p' /etc/resolv.conf || warn '/etc/resolv.conf unreadable'
printf '\nListening ports (local inspection only)\n'; if has_command ss; then ss -lntu; elif has_command netstat; then netstat -lntu; else warn 'ss/netstat unavailable'; fi
