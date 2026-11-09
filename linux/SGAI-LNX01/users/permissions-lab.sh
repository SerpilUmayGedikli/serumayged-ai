#!/usr/bin/env bash
set -euo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); source "$base_dir/scripts/common.sh"
lab_dir="$base_dir/lab-filesystem"
case "${1:-}" in --help|-h) usage "$0 [--reset]"; exit 0;; --reset) rm -rf -- "$lab_dir";; '') ;; *) die 'Bilinmeyen seçenek';; esac
mkdir -p -- "$lab_dir"; require_directory "$lab_dir"
[[ $(realpath "$lab_dir") == "$(realpath "$base_dir")/lab-filesystem" ]] || die 'Laboratuvar sınırı doğrulanamadı'
umask 027
touch "$lab_dir/file-644" "$lab_dir/script-755" "$lab_dir/team-file-640" "$lab_dir/private-700"
mkdir -p "$lab_dir/directory-750" "$lab_dir/team-setgid-2770" "$lab_dir/shared-sticky-1777"
chmod 644 "$lab_dir/file-644"; chmod 755 "$lab_dir/script-755"; chmod 640 "$lab_dir/team-file-640"; chmod 700 "$lab_dir/private-700"
chmod 750 "$lab_dir/directory-750"; chmod 2770 "$lab_dir/team-setgid-2770"; chmod 1777 "$lab_dir/shared-sticky-1777"
printf 'Laboratuvar: %s\n' "$lab_dir"; stat -c '%A %a %U:%G %n' "$lab_dir"/* "$lab_dir"/directory-750
cat <<'EOF'
644: owner rw, group/other r — normal belge; gizli veri için uygun değildir.
755: owner rwx, diğerleri rx — betik/dizin; yazma yalnızca sahibinde.
750: owner rwx, group rx, other yok — ekip dizini.
700: yalnız owner rwx — özel içerik.
2770: setgid + ekip rwx — yeni içerik grup miras alır; güvenilir ekip gerekir.
1777: sticky + herkes rwx — /tmp benzeri; başkalarının dosyasını yalnız sahibi silebilir.
ACL: getfacl/setfacl kurulu değilse ayrıca paket kurulumu gerekir; bu betik kurulum yapmaz.
EOF
has_command getfacl && getfacl -p "$lab_dir/team-setgid-2770" || warn 'ACL araçları kurulu değil; isteğe bağlı: sudo apt install acl (manuel onay gerektirir)'
