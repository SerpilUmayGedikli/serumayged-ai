#!/usr/bin/env bash
# SGAI-LNX01 user audit (read-only). Reads the passwd and group databases, /etc/shells and /etc/login.defs.
# Never reads the password hash database, never prints GECOS (real names) and never changes accounts.
set -uo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=common.sh
source "$base_dir/scripts/common.sh"

help() {
  cat <<'EOF'
Usage: user_audit.sh [--json] [--output FILE]
       user_audit.sh --help | --version

Read-only user inventory: UID/GID, login shell, groups, system vs. normal accounts, UID 0 accounts,
sudo/wheel/admin members and empty or invalid shells. Password hashes are never read and real names
(GECOS) are never printed. Results go to the terminal only, unless --output FILE is given explicitly
(the file must not exist yet; it is created with mode 600).

Exit codes: 0 OK, 1 WARNING, 2 CRITICAL, 64 usage error, 66 passwd/group file unreadable, 73 output refused.
CRITICAL: a UID 0 account other than root. WARNING: empty shell, a login shell not listed in /etc/shells.
EOF
}

json=false output=""
while (( $# )); do
  case $1 in
    --json) json=true ;;
    --output) sgai_need_value "$1" "${2:-}"; output=$2; shift ;;
    -h|--help) help; exit 0 ;;
    --version) sgai_print_version; exit 0 ;;
    *) sgai_usage_error "unknown option: $1" ;;
  esac
  shift
done
sgai_require_cmd awk
for f in "$SGAI_PASSWD_FILE" "$SGAI_GROUP_FILE"; do [[ -r $f ]] || sgai_die "$SGAI_EXIT_NOINPUT" "cannot read $f"; done

uid_min=$(awk '$1 == "UID_MIN" { print $2; exit }' "$SGAI_LOGIN_DEFS" 2>/dev/null); sgai_is_uint "${uid_min:-x}" || uid_min=1000
uid_max=$(awk '$1 == "UID_MAX" { print $2; exit }' "$SGAI_LOGIN_DEFS" 2>/dev/null); sgai_is_uint "${uid_max:-x}" || uid_max=60000
valid_shells=$(grep -Ev '^[[:space:]]*(#|$)' "$SGAI_SHELLS_FILE" 2>/dev/null | tr '\n' ' ')

# One line per account: name, uid, gid, class, shell, shell_state, groups (no GECOS, no home of other users' secrets).
rows=$(awk -F: -v umin="$uid_min" -v umax="$uid_max" -v shells=" $valid_shells " '
  FNR == NR { gname[$3] = $1; n = split($4, m, ","); for (i = 1; i <= n; i++) if (m[i] != "") sup[m[i]] = sup[m[i]] "," $1; next }
  /^[[:space:]]*(#|$)/ { next }
  {
    name = $1; uid = $3; gid = $4; shell = $7
    cls = (uid == 0) ? "root" : ((uid >= umin && uid <= umax) ? "normal" : "system")
    if (shell == "") state = "empty"
    else if (shell ~ /(nologin|\/false)$/) state = "no-login"
    else if (index(shells, " " shell " ")) state = "valid"
    else state = "invalid"
    groups = (gid in gname) ? gname[gid] : gid
    groups = groups sup[name]
    printf "%s\037%s\037%s\037%s\037%s\037%s\037%s\n", name, uid, gid, cls, shell, state, groups
  }' "$SGAI_GROUP_FILE" "$SGAI_PASSWD_FILE")

findings=()
add() { sgai_note_severity "$1"; findings+=("$1|$2"); }
total=0 n_system=0 n_normal=0 n_root=0
while IFS=$'\037' read -r name uid gid cls shell state groups; do
  [[ -n ${name:-} ]] || continue
  total=$((total + 1))
  case $cls in system) n_system=$((n_system + 1)) ;; normal) n_normal=$((n_normal + 1)) ;; root) n_root=$((n_root + 1)) ;; esac
  [[ $uid == 0 && $name != root ]] && add CRITICAL "account '$name' has UID 0"
  [[ $state == empty ]] && add WARNING "account '$name' has an empty shell field (defaults to /bin/sh)"
  [[ $state == invalid ]] && add WARNING "account '$name' uses shell '$shell' which is not listed in $SGAI_SHELLS_FILE"
done <<< "$rows"
admin_groups=()
for g in sudo wheel admin; do
  if awk -F: -v g="$g" '$1 == g { found = 1 } END { exit !found }' "$SGAI_GROUP_FILE"; then
    members=$(sgai_group_members "$g"); admin_groups+=("$g|$members")
    [[ -n $members ]] && add INFO "group '$g' (administrative) members: $members"
  fi
done
(( n_root == 0 )) && add WARNING "no root account found in $SGAI_PASSWD_FILE"
status=$SGAI_WORST

render_json() {
  printf '{"tool":"user_audit","version":%s,"server":"SGAI-LNX01","status":%s,' "$(sgai_json_str "$SGAI_TOOLKIT_VERSION")" "$(sgai_json_str "$(sgai_status_name "$status")")"
  printf '"uid_min":%s,"counts":{"total":%s,"system":%s,"normal":%s,"uid0":%s},"accounts":[' "$uid_min" "$total" "$n_system" "$n_normal" "$n_root"
  local sep=""
  while IFS=$'\037' read -r name uid gid cls shell state groups; do
    [[ -n ${name:-} ]] || continue
    printf '%s{"name":%s,"uid":%s,"gid":%s,"class":%s,"shell":%s,"shell_state":%s,"groups":[' "$sep" "$(sgai_json_str "$name")" "$(sgai_json_num "$uid")" "$(sgai_json_num "$gid")" "$(sgai_json_str "$cls")" "$(sgai_json_str "$shell")" "$(sgai_json_str "$state")"
    local gsep="" g
    IFS=, read -r -a glist <<< "$groups"
    for g in "${glist[@]+"${glist[@]}"}"; do [[ -n $g ]] && { printf '%s%s' "$gsep" "$(sgai_json_str "$g")"; gsep=","; }; done
    printf ']}'; sep=","
  done <<< "$rows"
  printf '],"admin_groups":{'
  sep=""
  for e in "${admin_groups[@]+"${admin_groups[@]}"}"; do
    printf '%s%s:[' "$sep" "$(sgai_json_str "${e%%|*}")"
    local msep="" m; IFS=, read -r -a mlist <<< "${e#*|}"
    for m in "${mlist[@]+"${mlist[@]}"}"; do [[ -n $m ]] && { printf '%s%s' "$msep" "$(sgai_json_str "$m")"; msep=","; }; done
    printf ']'; sep=","
  done
  printf '},"findings":['
  sep=""
  for f in "${findings[@]+"${findings[@]}"}"; do printf '%s{"severity":%s,"message":%s}' "$sep" "$(sgai_json_str "${f%%|*}")" "$(sgai_json_str "${f#*|}")"; sep=","; done
  printf ']}\n'
}
render_text() {
  printf 'SERUMAYGED AI - SGAI-LNX01 User Audit (read-only; password hashes and real names are not read)\n'
  printf 'Status: %s | accounts %s (root %s, system %s, normal %s; UID_MIN %s)\n' "$(sgai_status_name "$status")" "$total" "$n_root" "$n_system" "$n_normal" "$uid_min"
  printf '  %-20s %7s %7s %-7s %-9s %-22s %s\n' USER UID GID CLASS SHELL_OK SHELL GROUPS
  while IFS=$'\037' read -r name uid gid cls shell state groups; do
    [[ -n ${name:-} ]] && printf '  %-20s %7s %7s %-7s %-9s %-22s %s\n' "$name" "$uid" "$gid" "$cls" "$state" "${shell:-<empty>}" "$groups"
  done <<< "$rows"
  printf 'Findings:\n'
  if (( ${#findings[@]} )); then for f in "${findings[@]}"; do printf '  [%s] %s\n' "${f%%|*}" "${f#*|}"; done; else printf '  none\n'; fi
}

if $json; then report=$(render_json); else report=$(render_text); fi
printf '%s\n' "$report"
[[ -n $output ]] && sgai_write_output "$output" "$report"
exit "$status"
