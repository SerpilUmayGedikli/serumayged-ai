#!/usr/bin/env bash
set -o pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); source "$base_dir/scripts/common.sh"
valid_user() { [[ $1 =~ ^[a-z_][a-z0-9_-]{0,31}$ ]]; }
exists_user() { getent passwd "$1" >/dev/null 2>&1; }
help() { cat <<'EOF'
Kullanım: user-management.sh list-users|list-groups|inspect USER|exists USER|validate USER|propose-user USER|propose-group GROUP|apply-user USER --confirm
Varsayılan davranış salt-okunur veya dry-run'dır. apply-user yalnızca açık --confirm ile, kullanıcı yoksa sudo useradd komutunu çalıştırır; parola atamaz ve sudoers değiştirmez.
EOF
}
cmd=${1:-}; value=${2:-}
case "$cmd" in
 list-users) getent passwd | cut -d: -f1 ;;
 list-groups) getent group | cut -d: -f1 ;;
 inspect) [[ -n $value ]] || die 'Kullanıcı gerekli'; getent passwd "$value" || exit 1; id "$value" 2>/dev/null || true ;;
 exists) [[ -n $value ]] || die 'Kullanıcı gerekli'; exists_user "$value" && { echo 'exists'; exit 0; } || { echo 'absent'; exit 1; } ;;
 validate) [[ -n $value ]] || die 'Kullanıcı gerekli'; valid_user "$value" && { echo 'valid'; exit 0; } || { echo 'invalid'; exit 1; } ;;
 propose-user) valid_user "$value" || die 'Geçersiz kullanıcı adı'; echo "DRY-RUN: sudo useradd --create-home --shell /bin/bash -- '$value'" ;;
 propose-group) valid_user "$value" || die 'Geçersiz grup adı'; echo "DRY-RUN: sudo groupadd -- '$value'" ;;
 apply-user) valid_user "$value" || die 'Geçersiz kullanıcı adı'; [[ ${3:-} == --confirm ]] || die 'Uygulama için açık --confirm gerekir'; exists_user "$value" && die 'Kullanıcı zaten var; hiçbir şey yapılmadı'; info "Kullanıcı oluşturma isteniyor; parola atanmıyor"; sudo useradd --create-home --shell /bin/bash -- "$value" ;;
 --help|-h|'') help; [[ -n $cmd ]] && exit 0 || exit 2 ;;
 *) die "Bilinmeyen işlem: $cmd" ;;
esac
