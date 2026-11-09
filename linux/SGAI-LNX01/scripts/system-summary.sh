#!/usr/bin/env bash
set -euo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); source "$base_dir/scripts/common.sh"
case "${1:-}" in --help|-h) usage "$0"; exit 0;; '') ;; *) die 'Bilinmeyen seçenek';; esac
printf 'SERUMAYGED AI – SGAI-LNX01\nLogical Linux Infrastructure Server\n'
is_wsl && printf 'Environment: WSL2 Ubuntu (development lab; not a dedicated production server)\n' || printf 'Environment: Linux (verify platform before production use)\n'
"$base_dir/inventory/system-inventory.sh" | sed -n '2,6p'
