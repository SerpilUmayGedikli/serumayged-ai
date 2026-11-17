#!/usr/bin/env bash
# SGAI-LNX01 disk usage alert (read-only). Uses `df -P`; never deletes or cleans anything.
set -uo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=common.sh
source "$base_dir/scripts/common.sh"

help() {
  cat <<'EOF'
Usage: disk_alert.sh [--warning N] [--critical N] [--path DIR]... [--json]
       disk_alert.sh --help | --version

Checks filesystem usage against thresholds. Without --path the filesystem of / is checked.
--path may be repeated; paths with spaces are supported. Read-only: no file is deleted or cleaned.

  --warning N    usage percent for WARNING (default 80)
  --critical N   usage percent for CRITICAL (default 90); must be greater than --warning
  --path DIR     file or directory whose filesystem is checked (repeatable)
  --json         print one JSON object

Exit codes: 0 OK, 1 WARNING, 2 CRITICAL, 64 invalid threshold or option, 66 path not found, 69 df missing.
Example: disk_alert.sh --path /var --warning 75 --critical 90
EOF
}

warn=80 crit=90 json=false paths=()
while (( $# )); do
  case $1 in
    --warning) sgai_need_value "$1" "${2:-}"; warn=$2; shift ;;
    --critical) sgai_need_value "$1" "${2:-}"; crit=$2; shift ;;
    --path) [[ -n ${2:-} ]] || sgai_usage_error "option --path needs a value"; paths+=("$2"); shift ;;
    --json) json=true ;;
    -h|--help) help; exit 0 ;;
    --version) sgai_print_version; exit 0 ;;
    *) sgai_usage_error "unknown option: $1" ;;
  esac
  shift
done
sgai_require_percent --warning "$warn"; sgai_require_percent --critical "$crit"
(( 10#$warn < 10#$crit )) || sgai_usage_error "--warning ($warn) must be lower than --critical ($crit)"
(( ${#paths[@]} )) || paths=(/)
sgai_require_cmd df awk
for p in "${paths[@]}"; do [[ -e $p ]] || sgai_die "$SGAI_EXIT_NOINPUT" "path not found: $p"; done

rows=()
for p in "${paths[@]}"; do
  line=$(df -P -- "$p" 2>/dev/null | awk 'NR == 2 { mp = $6; for (i = 7; i <= NF; i++) mp = mp " " $i; pct = $5; sub(/%/, "", pct)
                                      printf "%s\037%d\037%d\037%d\037%s\037%s", $1, $2 / 1024, $3 / 1024, $4 / 1024, pct, mp }')
  if [[ -z $line ]]; then sgai_note_severity UNKNOWN; rows+=("$p"$'\037'"-"$'\037'0$'\037'0$'\037'0$'\037'"-"$'\037'"-"$'\037'UNKNOWN); continue; fi
  IFS=$'\037' read -r dev size used avail pct mp <<< "$line"
  if ! sgai_is_uint "$pct"; then sev=UNKNOWN
  elif (( pct >= 10#$crit )); then sev=CRITICAL
  elif (( pct >= 10#$warn )); then sev=WARNING
  else sev=OK; fi
  sgai_note_severity "$sev"
  rows+=("$p"$'\037'"$dev"$'\037'"$size"$'\037'"$used"$'\037'"$avail"$'\037'"$pct"$'\037'"$mp"$'\037'"$sev")
done
status=$SGAI_WORST

if $json; then
  printf '{"tool":"disk_alert","version":%s,"server":"SGAI-LNX01","status":%s,"thresholds":{"warning":%s,"critical":%s},"filesystems":[' \
    "$(sgai_json_str "$SGAI_TOOLKIT_VERSION")" "$(sgai_json_str "$(sgai_status_name "$status")")" "$((10#$warn))" "$((10#$crit))"
  sep=""
  for r in "${rows[@]}"; do
    IFS=$'\037' read -r p dev size used avail pct mp sev <<< "$r"
    printf '%s{"path":%s,"device":%s,"mount":%s,"size_mib":%s,"used_mib":%s,"available_mib":%s,"used_percent":%s,"severity":%s}' "$sep" \
      "$(sgai_json_str "$p")" "$(sgai_json_str "$dev")" "$(sgai_json_str "$mp")" "$(sgai_json_num "$size")" "$(sgai_json_num "$used")" "$(sgai_json_num "$avail")" "$(sgai_json_num "$pct")" "$(sgai_json_str "$sev")"
    sep=","
  done
  printf ']}\n'
else
  printf 'SGAI-LNX01 Disk Alert (read-only) - status %s (warning %s%%, critical %s%%)\n' "$(sgai_status_name "$status")" "$((10#$warn))" "$((10#$crit))"
  for r in "${rows[@]}"; do
    IFS=$'\037' read -r p dev size used avail pct mp sev <<< "$r"
    printf '  [%s] %s -> %s on %s: %s%% used, %s MiB free of %s MiB\n' "$sev" "$p" "$mp" "$dev" "$pct" "$avail" "$size"
  done
fi
exit "$status"
