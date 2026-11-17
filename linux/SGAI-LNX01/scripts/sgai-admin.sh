#!/usr/bin/env bash
# SGAI-LNX01 unified administration entry point (read-only). It only calls the toolkit commands.
set -uo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=common.sh
source "$base_dir/scripts/common.sh"

help() {
  cat <<'EOF'
Usage: sgai-admin.sh [--json] [--service UNIT]... [--disk-path DIR]... [--warning N] [--critical N]
       sgai-admin.sh --help | --version

One read-only health summary for SGAI-LNX01. It runs, in this order:
  1. server_health.sh    (uptime, load, CPU, memory, swap, filesystems)
  2. disk_alert.sh       (thresholds --warning/--critical, default 80/90; --disk-path repeatable, default /)
  3. service_monitor.sh  (only for units given with --service; otherwise SKIPPED)
  4. security_audit.sh   (SSH, permissions, sudo; world-writable scan is plan-only here)
The overall result is the worst component result. Nothing is started, stopped or changed.

Exit codes: 0 OK, 1 WARNING, 2 CRITICAL, 3 UNKNOWN (for example systemd missing), 64 usage error.
EOF
}

json=false services=() disk_paths=() warn=80 crit=90
while (( $# )); do
  case $1 in
    --json) json=true ;;
    --service) sgai_need_value "$1" "${2:-}"; services+=("$2"); shift ;;
    --disk-path) [[ -n ${2:-} ]] || sgai_usage_error "option --disk-path needs a value"; disk_paths+=("$2"); shift ;;
    --warning) sgai_need_value "$1" "${2:-}"; warn=$2; shift ;;
    --critical) sgai_need_value "$1" "${2:-}"; crit=$2; shift ;;
    -h|--help) help; exit 0 ;;
    --version) sgai_print_version; exit 0 ;;
    *) sgai_usage_error "unknown option: $1" ;;
  esac
  shift
done
sgai_require_percent --warning "$warn"; sgai_require_percent --critical "$crit"
(( 10#$warn < 10#$crit )) || sgai_usage_error "--warning must be lower than --critical"
for u in "${services[@]+"${services[@]}"}"; do sgai_valid_unit "$u" || sgai_usage_error "invalid unit name: '$u'"; done

tools="$base_dir/scripts"
disk_args=(--warning "$warn" --critical "$crit")
for p in "${disk_paths[@]+"${disk_paths[@]}"}"; do disk_args+=(--path "$p"); done

names=() codes=() outputs=()
run_component() {   # name, command... -> captures JSON output and exit code of one component
  local name=$1 out rc; shift
  out=$(SGAI_QUIET=1 bash "$@" --json 2>/dev/null); rc=$?
  names+=("$name"); codes+=("$rc"); outputs+=("$out")
}
run_component server_health "$tools/server_health.sh"
run_component disk_alert "$tools/disk_alert.sh" "${disk_args[@]}"
if (( ${#services[@]} )); then run_component service_monitor "$tools/service_monitor.sh" "${services[@]}"; fi
run_component security_audit "$tools/security_audit.sh"

overall=$SGAI_EXIT_OK
for i in "${!names[@]}"; do
  rc=${codes[$i]}
  case $rc in 0|1|2|3) ;; *) rc=3 ;; esac            # usage/dependency errors of a component count as UNKNOWN
  [[ ${outputs[$i]} == \{* ]] || rc=3                  # no JSON produced
  codes[$i]=$rc
  sgai_note_severity "$(sgai_status_name "$rc")"
done
overall=$SGAI_WORST

if $json; then
  printf '{"tool":"sgai-admin","version":%s,"server":"SGAI-LNX01","mode":"read-only","status":%s,"components":{' "$(sgai_json_str "$SGAI_TOOLKIT_VERSION")" "$(sgai_json_str "$(sgai_status_name "$overall")")"
  sep=""
  for i in "${!names[@]}"; do
    body=${outputs[$i]}; [[ $body == \{* ]] || body=null
    printf '%s%s:{"status":%s,"exit_code":%s,"report":%s}' "$sep" "$(sgai_json_str "${names[$i]}")" "$(sgai_json_str "$(sgai_status_name "${codes[$i]}")")" "${codes[$i]}" "$body"
    sep=","
  done
  (( ${#services[@]} )) || printf '%s"service_monitor":{"status":"SKIPPED","exit_code":null,"report":null}' "$sep"
  printf '}}\n'
else
  printf 'SERUMAYGED AI - SGAI-LNX01 administration summary (read-only)\n'
  for i in "${!names[@]}"; do printf '  %-16s %s\n' "${names[$i]}" "$(sgai_status_name "${codes[$i]}")"; done
  (( ${#services[@]} )) || printf '  %-16s %s\n' service_monitor 'SKIPPED (no --service given)'
  printf 'Overall: %s\n' "$(sgai_status_name "$overall")"
  printf 'Details: run the component with --help, or use sgai-admin.sh --json for the full reports.\n'
fi
exit "$overall"
