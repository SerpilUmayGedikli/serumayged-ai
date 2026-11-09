#!/usr/bin/env bash
set -o pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); source "$base_dir/scripts/common.sh"
case "${1:-}" in --help|-h) usage "$0"; exit 0 ;; '') ;; *) die "Bilinmeyen seçenek: $1";; esac
printf 'SERUMAYGED AI – SGAI-LNX01 Resource Report\n'
printf '\nCPU\n'; (lscpu 2>/dev/null | grep -E 'Model name|CPU\(s\)|Core\(s\)|Thread' || getconf _NPROCESSORS_ONLN) 2>/dev/null || warn 'CPU utility unavailable'
printf '\nMemory and swap\n'; free -h 2>/dev/null || warn 'free unavailable'
printf '\nFilesystems\n'; df -hT / 2>/dev/null || warn 'df unavailable'
printf '\nBlock devices (if available)\n'; has_command lsblk && lsblk -o NAME,SIZE,TYPE,MOUNTPOINTS || warn 'lsblk unavailable'
