#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
bash "$root/users/permissions-lab.sh" >/dev/null
lab="$root/lab-filesystem"
[[ -f "$lab/file-644" && -d "$lab/team-setgid-2770" && -d "$lab/shared-sticky-1777" ]]
fs_type=$(stat -f -c %T "$lab")
if [[ $fs_type != 9p && $fs_type != v9fs && $fs_type != fuseblk && $fs_type != drvfs ]]; then
  [[ $(stat -c %a "$lab/file-644") == 644 ]]
  [[ $(stat -c %a "$lab/team-setgid-2770") == 2770 ]]
  [[ $(stat -c %a "$lab/shared-sticky-1777") == 1777 ]]
else
  echo "INFO permission bit assertions skipped on $fs_type; WSL-mounted Windows filesystems may not retain POSIX modes"
fi
case "$(realpath "$lab")" in "$(realpath "$root")"/*) ;; *) exit 1;; esac
echo 'PASS permissions lab isolated'
