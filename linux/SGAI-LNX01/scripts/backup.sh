#!/usr/bin/env bash
# SGAI-LNX01 backup utility. DRY-RUN BY DEFAULT: without --apply nothing is written anywhere.
# This is a small tar.gz helper for explicitly named directories; it does NOT replace the planned
# SGAI-BKP01 backup design (Restic is only a candidate there) and has no retention or cleanup.
set -uo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=common.sh
source "$base_dir/scripts/common.sh"

help() {
  cat <<'EOF'
Usage: backup.sh --source DIR [--source DIR]... --dest DIR [--allow-critical DIR]... [--apply]
       backup.sh --verify ARCHIVE
       backup.sh --help | --version

Default (dry-run): checks the sources and the destination, counts the files, estimates the size,
lists what is excluded and prints the planned archive name. Nothing is written.
--apply creates <DEST>/sgai-backup-<UTC time>.tar.gz plus a .sha256 file and verifies the archive
(gzip test, entry count, checksum). Existing files are never overwritten; nothing is ever deleted.

Safety rules (always on):
  * only the directories given with --source are read; sources are never widened
  * /, /etc, /home, /root, /var, /usr, /boot, /opt, /srv, /bin, /sbin, /lib need a matching
    --allow-critical DIR for that exact directory
  * the repository itself, and any path naming fitlog or supabase, is refused as source or destination
  * the destination must already exist, must not be inside a source and no source may be inside it
  * sensitive files are always excluded: .env*, *.pem, *.key, *.p12, *.pfx, *.jks, *.kdbx, *.ppk,
    SSH private keys (id_rsa, id_ecdsa, id_ed25519, id_dsa), .netrc, .pgpass, .git-credentials,
    .npmrc, .pypirc, credentials*, *secret*, *token*, and the directories .ssh, .gnupg, .aws,
    .kube, .docker, *fitlog*, *supabase*
  * only regular files are archived (symlinks and empty directories are not)

Exit codes: 0 OK, 2 verification failed, 64 usage error, 66 source/archive missing, 69 missing command,
73 destination refused or not writable.
EOF
}

sources=() allow=() dest="" apply=false verify=""
while (( $# )); do
  case $1 in
    --source) [[ -n ${2:-} ]] || sgai_usage_error "option --source needs a directory"; sources+=("$2"); shift ;;
    --dest) [[ -n ${2:-} ]] || sgai_usage_error "option --dest needs a directory"; dest=$2; shift ;;
    --allow-critical) [[ -n ${2:-} ]] || sgai_usage_error "option --allow-critical needs a directory"; allow+=("$2"); shift ;;
    --apply) apply=true ;;
    --verify) [[ -n ${2:-} ]] || sgai_usage_error "option --verify needs an archive"; verify=$2; shift ;;
    -h|--help) help; exit 0 ;;
    --version) sgai_print_version; exit 0 ;;
    *) sgai_usage_error "unknown option: $1" ;;
  esac
  shift
done
sgai_require_cmd find tar gzip sha256sum awk df

verify_archive() {   # $1 archive, $2 expected entry count (or empty) -> 0 ok, 2 failed
  local archive=$1 expected=${2:-} entries rc=0 sum_file="$1.sha256"
  if gzip -t -- "$archive" 2>/dev/null; then printf '  gzip integrity: OK\n'; else printf '  gzip integrity: FAILED\n'; rc=2; fi
  entries=$(tar -tzf "$archive" 2>/dev/null | wc -l | tr -d ' ') || entries=0
  if [[ -n $expected ]]; then
    if [[ $entries == "$expected" ]]; then printf '  entries: %s (expected %s) OK\n' "$entries" "$expected"; else printf '  entries: %s (expected %s) FAILED\n' "$entries" "$expected"; rc=2; fi
  else printf '  entries: %s\n' "$entries"; fi
  if [[ -f $sum_file ]]; then
    if (cd "$(dirname -- "$archive")" && sha256sum -c --status -- "$(basename -- "$sum_file")" 2>/dev/null); then printf '  sha256: OK\n'; else printf '  sha256: MISMATCH\n'; rc=2; fi
  else printf '  sha256: no checksum file\n'; fi
  return "$rc"
}

if [[ -n $verify ]]; then
  (( ${#sources[@]} == 0 )) && [[ -z $dest ]] && ! $apply || sgai_usage_error "--verify cannot be combined with other options"
  [[ -f $verify && -r $verify ]] || sgai_die "$SGAI_EXIT_NOINPUT" "archive not found or unreadable: $verify"
  printf 'SGAI-LNX01 Backup verify (read-only): %s\n' "$verify"
  verify_archive "$verify" && { printf 'Result: OK\n'; exit 0; }
  printf 'Result: FAILED\n'; exit "$SGAI_EXIT_CRITICAL"
fi

(( ${#sources[@]} )) || sgai_usage_error "at least one --source DIR is required"
[[ -n $dest ]] || sgai_usage_error "--dest DIR is required"
resolve() { (cd -- "$1" 2>/dev/null && pwd -P); }
CRITICAL_DIRS=(/ /etc /home /root /var /usr /boot /opt /srv /bin /sbin /lib)
repo=$(resolve "$SGAI_REPO_ROOT")
refuse_name() { [[ ${1,,} == *fitlog* || ${1,,} == *supabase* ]]; }

[[ -d $dest ]] || sgai_die "$SGAI_EXIT_CANTCREATE" "destination does not exist (it is never created automatically): $dest"
dest_abs=$(resolve "$dest")
refuse_name "$dest_abs" && sgai_die "$SGAI_EXIT_CANTCREATE" "destination refused (protected fitlog/supabase path): $dest_abs"
[[ -n $repo ]] && sgai_path_inside "$dest_abs" "$repo" && sgai_die "$SGAI_EXIT_CANTCREATE" "destination inside the repository is refused: $dest_abs"

src_abs=()
for s in "${sources[@]}"; do
  [[ -d $s ]] || sgai_die "$SGAI_EXIT_NOINPUT" "source is not an existing directory: $s"
  a=$(resolve "$s")
  refuse_name "$a" && sgai_die "$SGAI_EXIT_CANTCREATE" "source refused (protected fitlog/supabase path): $a"
  if [[ -n $repo ]] && { sgai_path_inside "$a" "$repo" || sgai_path_inside "$repo" "$a"; }; then
    sgai_die "$SGAI_EXIT_CANTCREATE" "source refused: it is or contains the repository: $a"
  fi
  for c in "${CRITICAL_DIRS[@]}"; do
    if [[ $a == "$c" ]]; then
      ok=false; for x in "${allow[@]+"${allow[@]}"}"; do [[ $(resolve "$x") == "$a" ]] && ok=true; done
      $ok || sgai_die "$SGAI_EXIT_USAGE" "critical directory $a needs an explicit --allow-critical $a"
    fi
  done
  sgai_path_inside "$dest_abs" "$a" && sgai_die "$SGAI_EXIT_CANTCREATE" "destination $dest_abs is inside source $a"
  sgai_path_inside "$a" "$dest_abs" && sgai_die "$SGAI_EXIT_CANTCREATE" "source $a is inside destination $dest_abs"
  src_abs+=("$a")
done

# find expressions shared by counting and archiving, so the plan and the archive contain the same files.
PRUNE_DIRS=( -name .ssh -o -name .gnupg -o -name .aws -o -name .kube -o -name .docker -o -iname '*fitlog*' -o -iname '*supabase*' )
SENSITIVE=( -name '.env' -o -name '.env.*' -o -name '*.env' -o -name '*.pem' -o -name '*.key' -o -name '*.p12' -o -name '*.pfx'
            -o -name '*.jks' -o -name '*.kdbx' -o -name '*.ppk' -o -name 'id_rsa' -o -name 'id_ecdsa' -o -name 'id_ed25519' -o -name 'id_dsa'
            -o -name 'id_*_sk' -o -name '.netrc' -o -name '.pgpass' -o -name '.git-credentials' -o -name '.npmrc' -o -name '.pypirc'
            -o -iname 'credentials*' -o -iname '*secret*' -o -iname '*token*' )
list_files() {   # $1 parent, $2 name -> NUL-separated relative paths of included regular files
  (cd -- "$1" && find "./$2" \( -type d \( "${PRUNE_DIRS[@]}" \) -prune \) -o \( -type f ! \( "${SENSITIVE[@]}" \) -print0 \))
}
count_excluded() {
  (cd -- "$1" && { find "./$2" -type d \( "${PRUNE_DIRS[@]}" \) -prune -print; find "./$2" \( -type d \( "${PRUNE_DIRS[@]}" \) -prune \) -o \( -type f \( "${SENSITIVE[@]}" \) -print \); } 2>/dev/null | wc -l | tr -d ' ')
}

total_files=0 total_bytes=0 total_excl=0
printf 'SGAI-LNX01 Backup %s\n' "$($apply && echo '(APPLY: an archive will be written)' || echo '(DRY-RUN: nothing is written)')"
for a in "${src_abs[@]}"; do
  parent=$(dirname -- "$a"); name=$(basename -- "$a")
  [[ $a == / ]] && { parent=/; name=.; }
  stats=$(list_files "$parent" "$name" | tr '\0' '\n' | awk '{ n++ } END { print n + 0 }')
  bytes=$(cd -- "$parent" && find "./$name" \( -type d \( "${PRUNE_DIRS[@]}" \) -prune \) -o \( -type f ! \( "${SENSITIVE[@]}" \) -printf '%s\n' \) 2>/dev/null | awk '{ s += $1 } END { printf "%d", s }')
  excl=$(count_excluded "$parent" "$name")
  printf '  source %s: %s files, %s bytes, %s sensitive files/directories excluded\n' "$a" "$stats" "$bytes" "$excl"
  total_files=$((total_files + stats)); total_bytes=$((total_bytes + bytes)); total_excl=$((total_excl + excl))
done
free_kib=$(df -Pk -- "$dest_abs" 2>/dev/null | awk 'NR == 2 { print $4 }')
archive="$dest_abs/sgai-backup-$(date -u +%Y%m%dT%H%M%SZ).tar.gz"
printf '  destination: %s (writable: %s, free: %s KiB)\n' "$dest_abs" "$([[ -w $dest_abs ]] && echo yes || echo no)" "${free_kib:-unknown}"
printf '  total: %s files, %s bytes (uncompressed estimate); %s excluded\n' "$total_files" "$total_bytes" "$total_excl"
printf '  planned archive: %s\n' "$archive"
[[ -w $dest_abs ]] || sgai_die "$SGAI_EXIT_CANTCREATE" "destination is not writable: $dest_abs"
if [[ -n $free_kib ]] && (( total_bytes / 1024 > free_kib )); then sgai_die "$SGAI_EXIT_CANTCREATE" "not enough free space in $dest_abs"; fi
(( total_files > 0 )) || sgai_die "$SGAI_EXIT_NOINPUT" "nothing to back up (no regular files after exclusions)"

if ! $apply; then
  printf 'DRY-RUN complete: no archive written. Re-run with --apply to create it.\n'
  exit 0
fi

[[ -e $archive || -e $archive.sha256 ]] && sgai_die "$SGAI_EXIT_CANTCREATE" "refusing to overwrite $archive"
# One tar run; every source contributes "-C PARENT -T <(list)" with the same find expression as the plan.
# Arguments are quoted with printf %q before eval, so names with spaces or shell characters stay literal.
tar_cmd="tar -czf -"
for a in "${src_abs[@]}"; do
  parent=$(dirname -- "$a"); name=$(basename -- "$a"); [[ $a == / ]] && { parent=/; name=.; }
  tar_cmd+=" -C $(printf '%q' "$parent") --null --no-recursion -T <(list_files $(printf '%q' "$parent") $(printf '%q' "$name"))"
done
(umask 077; set -o noclobber; eval "$tar_cmd" > "$archive") || sgai_die "$SGAI_EXIT_CANTCREATE" "tar failed; the partial file (if any) was left in place for inspection: $archive"
(cd -- "$dest_abs" && umask 077 && set -o noclobber && sha256sum -- "$(basename -- "$archive")" > "$(basename -- "$archive").sha256") ||
  sgai_die "$SGAI_EXIT_CANTCREATE" "could not write the checksum file"
printf 'Archive written: %s\nVerification:\n' "$archive"
if verify_archive "$archive" "$total_files"; then printf 'Result: OK\n'; exit 0; fi
printf 'Result: FAILED (the archive was kept; nothing was deleted)\n'
exit "$SGAI_EXIT_CRITICAL"
