#!/usr/bin/env bash
set -o pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); source "$base_dir/scripts/common.sh"
valid_name() { [[ $1 =~ ^[a-z_][a-z0-9_-]{0,31}$ ]]; }
help() { printf '%s\n' 'Kullanım: group-management.sh list|exists GROUP|propose-create GROUP|propose-membership USER GROUP'; }
case "${1:-}" in
 list) getent group | cut -d: -f1 ;;
 exists) [[ -n ${2:-} ]] || die 'Grup gerekli'; getent group "$2" >/dev/null && { echo exists; exit 0; } || { echo absent; exit 1; } ;;
 propose-create) valid_name "${2:-}" || die 'Geçersiz grup adı'; echo "DRY-RUN: sudo groupadd -- '$2'" ;;
 propose-membership) valid_name "${2:-}" && valid_name "${3:-}" || die 'Geçersiz kullanıcı/grup adı'; echo "DRY-RUN: sudo usermod -aG '$3' -- '$2'" ;;
 --help|-h|'') help; [[ -n ${1:-} ]] && exit 0 || exit 2 ;;
 *) die 'Bilinmeyen işlem' ;;
esac
