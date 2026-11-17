#!/usr/bin/env bash
# SGAI-LNX01 security audit (read-only). Reports findings; never changes SSH, sudo, firewall, users or permissions.
set -uo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=common.sh
source "$base_dir/scripts/common.sh"

help() {
  cat <<'EOF'
Usage: security_audit.sh [--json] [--scan-world-writable DIR]... [--max-depth N] [--max-results N]
       security_audit.sh --help | --version

Read-only audit with INFO / WARNING / CRITICAL findings:
  * sshd_config (and its Include files): PermitRootLogin, PasswordAuthentication,
    PubkeyAuthentication, PermitEmptyPasswords - first value wins, as in sshd; Match blocks are not evaluated
  * permissions (metadata only, via stat) of passwd, group, shadow, sudoers and sshd_config
  * sudo: members of sudo/wheel/admin, NOPASSWD rules (only if the sudoers files are readable)
  * world-writable files: only planned by default; --scan-world-writable DIR runs a bounded
    `find DIR -xdev -maxdepth N -perm -0002` (no symlinks, no sticky directories) and stops after N results

Nothing is changed: no hardening, no chmod, no service or account change.
Exit codes: 0 OK/INFO only, 1 WARNING, 2 CRITICAL, 64 usage error, 69 missing command.
EOF
}

json=false scan_dirs=() max_depth=3 max_results=50
while (( $# )); do
  case $1 in
    --json) json=true ;;
    --scan-world-writable) [[ -n ${2:-} ]] || sgai_usage_error "option $1 needs a directory"; scan_dirs+=("$2"); shift ;;
    --max-depth) sgai_need_value "$1" "${2:-}"; max_depth=$2; shift ;;
    --max-results) sgai_need_value "$1" "${2:-}"; max_results=$2; shift ;;
    -h|--help) help; exit 0 ;;
    --version) sgai_print_version; exit 0 ;;
    *) sgai_usage_error "unknown option: $1" ;;
  esac
  shift
done
sgai_is_uint "$max_depth" && (( 10#$max_depth >= 1 && 10#$max_depth <= 10 )) || sgai_usage_error "--max-depth must be 1..10"
sgai_is_uint "$max_results" && (( 10#$max_results >= 1 && 10#$max_results <= 1000 )) || sgai_usage_error "--max-results must be 1..1000"
for d in "${scan_dirs[@]+"${scan_dirs[@]}"}"; do [[ -d $d ]] || sgai_usage_error "not a directory: $d"; done
sgai_require_cmd awk stat
SGAI_SHADOW_FILE=${SGAI_SHADOW_FILE:-/etc/shadow}   # metadata (stat) only; the content is never opened

findings=()
add() { sgai_note_severity "$1"; findings+=("$1|$2|$3"); }   # severity|area|message

# --- SSH --------------------------------------------------------------------------------------------
ssh_stop=0
# sshd_settings FILE [DEPTH] -> "key value" lines in sshd order; Include is expanded one level with a pure
# filename glob (compgen -G, no command execution) and reading stops at the first Match block.
sshd_settings() {
  local file=$1 depth=${2:-0} line key val pat inc base
  base=$(dirname -- "$SGAI_SSHD_CONFIG")
  while IFS= read -r line || [[ -n $line ]]; do
    line=${line%%#*}; line=${line%$'\r'}
    read -r key val <<< "${line//=/ }"
    [[ -n ${key:-} ]] || continue
    key=${key,,}
    if [[ $key == match ]]; then ssh_stop=1; return; fi
    if [[ $key == include ]]; then
      (( depth == 0 )) || continue
      local pats=(); read -r -a pats <<< "$val"
      for pat in "${pats[@]+"${pats[@]}"}"; do
        [[ $pat == /* ]] || pat="$base/$pat"
        while IFS= read -r inc; do
          [[ -f $inc && -r $inc ]] && sshd_settings "$inc" 1
          (( ssh_stop )) && return
        done < <(compgen -G "$pat" | sort)
      done
      continue
    fi
    printf '%s %s\n' "$key" "${val,,}"
  done < "$file"
}
first_value() { awk -v k="$1" '$1 == k { print $2; exit }' <<< "$ssh_kv"; }
ssh_present=false
if [[ -f $SGAI_SSHD_CONFIG ]]; then
  if [[ -r $SGAI_SSHD_CONFIG ]]; then
    ssh_present=true
    ssh_kv=$(sshd_settings "$SGAI_SSHD_CONFIG")
    root_login=$(first_value permitrootlogin); pw_auth=$(first_value passwordauthentication)
    pk_auth=$(first_value pubkeyauthentication); empty_pw=$(first_value permitemptypasswords)
    case ${root_login:-default} in
      yes) add CRITICAL ssh "PermitRootLogin yes: root may log in with a password" ;;
      no) add INFO ssh "PermitRootLogin no" ;;
      prohibit-password|without-password) add WARNING ssh "PermitRootLogin $root_login: root may log in with a key" ;;
      forced-commands-only) add WARNING ssh "PermitRootLogin forced-commands-only" ;;
      default) add WARNING ssh "PermitRootLogin not set: OpenSSH default is prohibit-password" ;;
      *) add WARNING ssh "PermitRootLogin has an unexpected value: $root_login" ;;
    esac
    case ${pw_auth:-default} in
      no) add INFO ssh "PasswordAuthentication no" ;;
      yes) add WARNING ssh "PasswordAuthentication yes: password logins are allowed" ;;
      default) add WARNING ssh "PasswordAuthentication not set: OpenSSH default is yes" ;;
      *) add WARNING ssh "PasswordAuthentication has an unexpected value: $pw_auth" ;;
    esac
    case ${pk_auth:-default} in
      yes|default) add INFO ssh "PubkeyAuthentication ${pk_auth:-not set (default yes)}" ;;
      no) add WARNING ssh "PubkeyAuthentication no: key-based login disabled" ;;
      *) add WARNING ssh "PubkeyAuthentication has an unexpected value: $pk_auth" ;;
    esac
    [[ ${empty_pw:-no} == yes ]] && add CRITICAL ssh "PermitEmptyPasswords yes"
    grep -qiE '^[[:space:]]*match[[:space:]]' "$SGAI_SSHD_CONFIG" && add INFO ssh "Match blocks present: their overrides are not evaluated by this audit"
  else
    add WARNING ssh "$SGAI_SSHD_CONFIG exists but is not readable (run as a user with read access)"
  fi
else
  add INFO ssh "no sshd configuration at $SGAI_SSHD_CONFIG (SSH server not installed or not configured)"
fi

# --- critical file permissions (metadata only) --------------------------------------------------------
check_mode() {   # path, max-allowed-mask description: area check
  local path=$1 rule=$2 mode
  [[ -e $path ]] || { add INFO permissions "$path not present"; return; }
  mode=$(stat -c '%a' -- "$path" 2>/dev/null) || { add WARNING permissions "cannot stat $path"; return; }
  [[ $mode =~ ^[0-7]+$ ]] || { add WARNING permissions "unexpected mode '$mode' for $path"; return; }
  local m=$((8#$mode)) o=$((8#$mode & 7)) g=$(((8#$mode >> 3) & 7))
  case $rule in
    public-readonly)   # passwd, group: no group/other write
      if (( (m & 8#022) != 0 )); then add CRITICAL permissions "$path is group/world-writable (mode $mode)"; else add INFO permissions "$path mode $mode"; fi ;;
    secret)            # shadow, sudoers: not world-readable or writable, no group write
      if (( (o & 2) != 0 || (g & 2) != 0 )); then add CRITICAL permissions "$path is writable by group/others (mode $mode)"
      elif (( (o & 4) != 0 )); then add CRITICAL permissions "$path is world-readable (mode $mode)"
      else add INFO permissions "$path mode $mode"; fi ;;
    config)            # sshd_config: not group/world-writable
      if (( (m & 8#022) != 0 )); then add WARNING permissions "$path is group/world-writable (mode $mode)"; else add INFO permissions "$path mode $mode"; fi ;;
  esac
}
check_mode "$SGAI_PASSWD_FILE" public-readonly
check_mode "$SGAI_GROUP_FILE" public-readonly
check_mode "$SGAI_SHADOW_FILE" secret
check_mode "$SGAI_SUDOERS" secret
[[ -e $SGAI_SSHD_CONFIG ]] && check_mode "$SGAI_SSHD_CONFIG" config

# --- sudo ---------------------------------------------------------------------------------------------
if [[ -r $SGAI_GROUP_FILE ]]; then
  for g in sudo wheel admin; do
    members=$(sgai_group_members "$g")
    [[ -n $members ]] && add INFO sudo "group '$g' members (administrative access): $members"
  done
fi
sudo_files=()
[[ -r $SGAI_SUDOERS ]] && sudo_files+=("$SGAI_SUDOERS")
if [[ -d $SGAI_SUDOERS_DIR ]]; then
  while IFS= read -r -d '' f; do [[ -r $f ]] && sudo_files+=("$f"); done < <(find "$SGAI_SUDOERS_DIR" -maxdepth 1 -type f ! -name '*~' ! -name '*.*' -print0 2>/dev/null)
fi
if (( ${#sudo_files[@]} )); then
  while IFS= read -r hit; do
    [[ -n $hit ]] && add WARNING sudo "NOPASSWD rule: $hit"
  done < <(awk '/^[[:space:]]*#/ { next } /NOPASSWD/ { gsub(/[ \t]+/, " "); print FILENAME ": " $0 }' "${sudo_files[@]}" 2>/dev/null)
  while IFS= read -r hit; do
    [[ -n $hit ]] && add INFO sudo "full sudo rule for a single user: $hit"
  done < <(awk '/^[[:space:]]*(#|Defaults|%|$)/ { next } $0 ~ /ALL[ \t]*=[ \t]*\(ALL(:ALL)?\)[ \t]*(NOPASSWD:[ \t]*)?ALL/ && $1 != "root" { gsub(/[ \t]+/, " "); print FILENAME ": " $0 }' "${sudo_files[@]}" 2>/dev/null)
elif [[ -e $SGAI_SUDOERS ]]; then
  add INFO sudo "sudoers is not readable without root; rule checks skipped"
fi

# --- world-writable files -----------------------------------------------------------------------------
ww_plan="find <DIR> -xdev -maxdepth $max_depth \\( -type f -o -type d \\) -perm -0002 ! -perm -1000 -print (stops after $max_results results)"
if (( ${#scan_dirs[@]} )); then
  for d in "${scan_dirs[@]}"; do
    count=0
    while IFS= read -r -d '' f; do
      count=$((count + 1))
      (( count > 10#$max_results )) && { add INFO world-writable "result limit $max_results reached in $d; scan stopped"; break; }
      add WARNING world-writable "world-writable: $f"
    done < <(find "$d" -xdev -maxdepth "$max_depth" \( -type f -o -type d \) -perm -0002 ! -perm -1000 -print0 2>/dev/null)
    (( count == 0 )) && add INFO world-writable "no world-writable files or non-sticky directories in $d (depth $max_depth)"
  done
else
  add INFO world-writable "not scanned (plan only). Suggested bounded scan: $ww_plan, for example on /etc, /usr/local and /opt"
fi
status=$SGAI_WORST

if $json; then
  printf '{"tool":"security_audit","version":%s,"server":"SGAI-LNX01","status":%s,"ssh_config_present":%s,"findings":[' \
    "$(sgai_json_str "$SGAI_TOOLKIT_VERSION")" "$(sgai_json_str "$(sgai_status_name "$status")")" "$(sgai_json_bool "$ssh_present")"
  sep=""
  for f in "${findings[@]+"${findings[@]}"}"; do
    IFS='|' read -r sev area msg <<< "$f"
    printf '%s{"severity":%s,"area":%s,"message":%s}' "$sep" "$(sgai_json_str "$sev")" "$(sgai_json_str "$area")" "$(sgai_json_str "$msg")"; sep=","
  done
  printf ']}\n'
else
  printf 'SGAI-LNX01 Security Audit (read-only; nothing was changed) - status %s\n' "$(sgai_status_name "$status")"
  for f in "${findings[@]+"${findings[@]}"}"; do IFS='|' read -r sev area msg <<< "$f"; printf '  [%-8s] %-15s %s\n' "$sev" "$area" "$msg"; done
fi
exit "$status"
