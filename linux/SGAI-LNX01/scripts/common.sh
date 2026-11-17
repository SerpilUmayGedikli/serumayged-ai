#!/usr/bin/env bash
# Shared safe helpers for SGAI-LNX01. Source this file; do not execute it directly.
set -o pipefail

# ---------------------------------------------------------------------------------------------------
# Phase 01 helpers (kept unchanged: inventory/, users/, services/, ssh/ and logging/ scripts use them)
# ---------------------------------------------------------------------------------------------------
log() { printf '[%s] %s\n' "$1" "$2" >&2; }
info() { log INFO "$*"; }
warn() { log WARN "$*"; }
error() { log ERROR "$*"; }
die() { error "$*"; exit 1; }
has_command() { command -v "$1" >/dev/null 2>&1; }
require_directory() { [[ -d "$1" ]] || die "Dizin bulunamadı: $1"; }
safe_tempdir() { mktemp -d "${TMPDIR:-/tmp}/sgai-lnx01.XXXXXX"; }
json_escape() { local s=${1//\\/\\\\}; s=${s//\"/\\\"}; s=${s//$'\n'/\\n}; printf '%s' "$s"; }
usage() { printf 'Kullanım: %s\n' "$1"; }
is_wsl() { grep -qiE '(microsoft|wsl)' /proc/sys/kernel/osrelease 2>/dev/null || [[ -n ${WSL_INTEROP:-} ]]; }
version_or_na() { has_command "$1" && "$@" 2>&1 | head -n 1 || printf 'not installed'; }

# ---------------------------------------------------------------------------------------------------
# Phase 21.21 toolkit library (sgai_* functions). Read-only by default; nothing here changes the system.
# ---------------------------------------------------------------------------------------------------
SGAI_TOOLKIT_VERSION="1.0.0"

# Exit code standard for every toolkit command (documented in docs/linux-admin-toolkit.md).
SGAI_EXIT_OK=0          # all checks passed
SGAI_EXIT_WARNING=1     # at least one WARNING finding
SGAI_EXIT_CRITICAL=2    # at least one CRITICAL finding
SGAI_EXIT_UNKNOWN=3     # the check could not be evaluated (for example systemd not available)
SGAI_EXIT_USAGE=64      # invalid option or argument
SGAI_EXIT_NOINPUT=66    # input file or directory missing or unreadable
SGAI_EXIT_UNAVAILABLE=69  # required command missing
SGAI_EXIT_CANTCREATE=73   # output could not be written (refused or failed)

# Locations, resolved from this file and therefore independent of the current working directory.
SGAI_LNX01_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
SGAI_REPO_ROOT=$(cd "$SGAI_LNX01_DIR/../.." && pwd)
SGAI_TOOL=${SGAI_TOOL:-$(basename "${0:-sgai}")}

# Input locations; overridable only so that tests can point the tools at fixtures.
SGAI_PROC_DIR=${SGAI_PROC_DIR:-/proc}
SGAI_OS_RELEASE=${SGAI_OS_RELEASE:-/etc/os-release}
SGAI_PASSWD_FILE=${SGAI_PASSWD_FILE:-/etc/passwd}
SGAI_GROUP_FILE=${SGAI_GROUP_FILE:-/etc/group}
SGAI_SHELLS_FILE=${SGAI_SHELLS_FILE:-/etc/shells}
SGAI_LOGIN_DEFS=${SGAI_LOGIN_DEFS:-/etc/login.defs}
SGAI_SSHD_CONFIG=${SGAI_SSHD_CONFIG:-/etc/ssh/sshd_config}
SGAI_SUDOERS=${SGAI_SUDOERS:-/etc/sudoers}
SGAI_SUDOERS_DIR=${SGAI_SUDOERS_DIR:-/etc/sudoers.d}
SGAI_SYSTEMD_RUNTIME_DIR=${SGAI_SYSTEMD_RUNTIME_DIR:-/run/systemd/system}

# sgai_log LEVEL MESSAGE... -> "2026-11-17T15:30:00+0300 [WARNING] tool: message" on stderr.
sgai_log() {
  local level=$1; shift
  [[ ${SGAI_QUIET:-0} == 1 && $level == INFO ]] && return 0
  printf '%s [%s] %s: %s\n' "$(date '+%Y-%m-%dT%H:%M:%S%z' 2>/dev/null)" "$level" "$SGAI_TOOL" "$*" >&2
}
sgai_info() { sgai_log INFO "$*"; }
sgai_warning() { sgai_log WARNING "$*"; }
sgai_error() { sgai_log ERROR "$*"; }
# sgai_die CODE MESSAGE... -> logs ERROR and exits with CODE.
sgai_die() { local code=$1; shift; sgai_error "$*"; exit "$code"; }
sgai_usage_error() { sgai_error "$*"; printf 'Try: %s --help\n' "$SGAI_TOOL" >&2; exit "$SGAI_EXIT_USAGE"; }
sgai_print_version() { printf '%s %s (SERUMAYGED AI SGAI-LNX01 toolkit)\n' "$SGAI_TOOL" "$SGAI_TOOLKIT_VERSION"; }

# sgai_require_cmd CMD... -> exit 69 naming every missing command.
sgai_require_cmd() {
  local missing=() c
  for c in "$@"; do command -v "$c" >/dev/null 2>&1 || missing+=("$c"); done
  (( ${#missing[@]} == 0 )) || sgai_die "$SGAI_EXIT_UNAVAILABLE" "required command(s) not found: ${missing[*]}"
}
sgai_is_root() { [[ ${SGAI_ASSUME_UID:-$(id -u 2>/dev/null || echo 65534)} == 0 ]]; }
# sgai_need_value OPTION VALUE -> usage error when an option is missing its value.
sgai_need_value() { [[ -n ${2:-} && ${2:0:2} != -- ]] || sgai_usage_error "option $1 needs a value"; }
sgai_is_uint() { [[ $1 =~ ^[0-9]+$ ]]; }
# sgai_require_percent NAME VALUE -> integer 0..100 or usage error.
sgai_require_percent() { sgai_is_uint "$2" && (( 10#$2 <= 100 )) || sgai_usage_error "$1 must be an integer between 0 and 100 (got '$2')"; }

# Severity helpers: track the worst result of a run.
SGAI_WORST=$SGAI_EXIT_OK
sgai_severity_code() { case $1 in OK|INFO) echo 0 ;; WARNING) echo 1 ;; CRITICAL) echo 2 ;; *) echo 3 ;; esac; }
sgai_note_severity() {
  local code; code=$(sgai_severity_code "$1")
  # CRITICAL (2) outranks UNKNOWN (3) for the overall result; UNKNOWN only outranks OK/WARNING.
  if (( code == 2 )) || { (( code == 3 )) && (( SGAI_WORST < 2 )); } || { (( code == 1 )) && (( SGAI_WORST == 0 )); }; then SGAI_WORST=$code; fi
}
sgai_status_name() { case $1 in 0) echo OK ;; 1) echo WARNING ;; 2) echo CRITICAL ;; *) echo UNKNOWN ;; esac; }

# JSON: strings are escaped (backslash, quote, control characters); numbers are emitted unquoted only if numeric.
sgai_json_str() {
  local s=$1
  s=${s//\\/\\\\}; s=${s//\"/\\\"}; s=${s//$'\n'/\\n}; s=${s//$'\r'/\\r}; s=${s//$'\t'/\\t}
  s=$(printf '%s' "$s" | tr -d '\000-\010\013\014\016-\037')
  printf '"%s"' "$s"
}
sgai_json_num() { if [[ $1 =~ ^-?[0-9]+(\.[0-9]+)?$ ]]; then printf '%s' "$1"; else printf 'null'; fi; }
sgai_json_bool() { if [[ $1 == true ]]; then printf 'true'; else printf 'false'; fi; }

# sgai_mask_secrets: stdin -> stdout with password/token/key-like values replaced by ***MASKED***.
sgai_mask_secrets() {
  sed -E \
    -e 's/((pass(word|wd)?|pwd|secret|token|api[_-]?key|access[_-]?key|client[_-]?secret|auth)[[:space:]]*[=:][[:space:]]*)("[^"]*"|'"'"'[^'"'"']*'"'"'|[^[:space:],;&]+)/\1***MASKED***/Ig' \
    -e 's/(Authorization:[[:space:]]*(Bearer|Basic)[[:space:]]+)[A-Za-z0-9._~+\/=-]+/\1***MASKED***/Ig' \
    -e 's/(AKIA)[0-9A-Z]{16}/\1***MASKED***/g' \
    -e 's/(gh[pousr]_)[A-Za-z0-9]{20,}/\1***MASKED***/g' \
    -e 's/(eyJ)[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}/\1***MASKED_JWT***/g' \
    -e 's/-----BEGIN [A-Z ]*PRIVATE KEY-----.*/***MASKED_PRIVATE_KEY***/'
}

# sgai_systemd_available -> true when systemctl exists and the system was booted with systemd (sd_booted check).
sgai_systemd_available() { command -v systemctl >/dev/null 2>&1 && [[ -d $SGAI_SYSTEMD_RUNTIME_DIR ]]; }
sgai_valid_unit() { [[ $1 =~ ^[A-Za-z0-9@._:\\-]+$ && ${1:0:1} != - ]]; }

# sgai_group_members GROUP -> comma-separated supplementary members and users whose primary gid is GROUP.
sgai_group_members() {
  local group=$1
  awk -F: -v g="$group" 'FNR==NR { if ($1 == g) { gid = $3; split($4, m, ","); for (i in m) if (m[i] != "") seen[m[i]] = 1 } next }
       gid != "" && $4 == gid { seen[$1] = 1 }
       END { n = 0; for (u in seen) out[++n] = u; for (i = 1; i <= n; i++) for (j = i + 1; j <= n; j++) if (out[j] < out[i]) { t = out[i]; out[i] = out[j]; out[j] = t }
             for (i = 1; i <= n; i++) printf "%s%s", (i > 1 ? "," : ""), out[i] }' "$SGAI_GROUP_FILE" "$SGAI_PASSWD_FILE" 2>/dev/null
}

# sgai_path_inside CHILD PARENT -> true when CHILD equals PARENT or is below it (both must exist).
sgai_path_inside() {
  local c p
  c=$(cd "$1" 2>/dev/null && pwd -P) || return 1
  p=$(cd "$2" 2>/dev/null && pwd -P) || return 1
  [[ $c == "$p" || $c == "$p"/* ]]
}

# sgai_write_output FILE CONTENT -> writes only when the user asked for it; never overwrites an existing file.
sgai_write_output() {
  local file=$1 content=$2
  [[ -e $file ]] && sgai_die "$SGAI_EXIT_CANTCREATE" "refusing to overwrite existing file: $file"
  [[ -d $(dirname -- "$file") ]] || sgai_die "$SGAI_EXIT_CANTCREATE" "output directory does not exist: $(dirname -- "$file")"
  (umask 077; printf '%s\n' "$content" > "$file") || sgai_die "$SGAI_EXIT_CANTCREATE" "could not write $file"
  sgai_info "report written to $file (mode 600)"
}
