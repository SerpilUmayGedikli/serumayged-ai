#!/usr/bin/env bash
# SGAI-LNX01 service monitor (read-only). Uses only `systemctl show`; never starts, stops or changes units.
set -uo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=common.sh
source "$base_dir/scripts/common.sh"

help() {
  cat <<'EOF'
Usage: service_monitor.sh [--json] UNIT [UNIT...]
       service_monitor.sh --help | --version

Reads the state of each systemd unit with `systemctl show` and classifies it as
active, inactive, failed, transitional (activating/deactivating/reloading) or not-found.
Observation only: no unit is started, stopped, restarted, enabled or disabled.

Exit codes: 0 all active, 1 at least one inactive/transitional, 2 at least one failed or not-found,
3 systemd not available, 64 usage error.
Example: service_monitor.sh ssh cron nginx
EOF
}

json=false units=()
while (( $# )); do
  case $1 in
    --json) json=true ;;
    -h|--help) help; exit 0 ;;
    --version) sgai_print_version; exit 0 ;;
    --) shift; units+=("$@"); break ;;
    -*) sgai_usage_error "unknown option: $1" ;;
    *) units+=("$1") ;;
  esac
  shift
done
(( ${#units[@]} )) || sgai_usage_error "at least one unit name is required"
for u in "${units[@]}"; do sgai_valid_unit "$u" || sgai_usage_error "invalid unit name: '$u'"; done

if ! sgai_systemd_available; then
  if $json; then
    printf '{"tool":"service_monitor","version":%s,"server":"SGAI-LNX01","status":"UNKNOWN","systemd":false,"services":[],"message":"systemd is not available"}\n' "$(sgai_json_str "$SGAI_TOOLKIT_VERSION")"
  else
    printf 'SGAI-LNX01 Service Monitor: systemd is not available (no systemctl or not booted with systemd); nothing checked.\n'
  fi
  exit "$SGAI_EXIT_UNKNOWN"
fi

results=()
for u in "${units[@]}"; do
  props=$(systemctl show "$u" --no-pager --property=Id,LoadState,ActiveState,SubState,UnitFileState,StateChangeTimestamp 2>/dev/null) || props=""
  get() { printf '%s\n' "$props" | awk -F= -v k="$1" '$1 == k { sub(/^[^=]*=/, ""); print; exit }'; }
  load=$(get LoadState); active=$(get ActiveState); sub=$(get SubState); file=$(get UnitFileState); since=$(get StateChangeTimestamp); id=$(get Id)
  if [[ -z $props || $load == not-found ]]; then state=not-found sev=CRITICAL
  else
    case $active in
      active) state=active sev=OK ;;
      failed) state=failed sev=CRITICAL ;;
      inactive) state=inactive sev=WARNING ;;
      activating|deactivating|reloading|refreshing) state=transitional sev=WARNING ;;
      *) state=unknown sev=UNKNOWN ;;
    esac
  fi
  sgai_note_severity "$sev"
  results+=("$u"$'\037'"${id:-$u}"$'\037'"$state"$'\037'"$sev"$'\037'"${load:-}"$'\037'"${active:-}"$'\037'"${sub:-}"$'\037'"${file:-}"$'\037'"${since:-}")
done
status=$SGAI_WORST

if $json; then
  printf '{"tool":"service_monitor","version":%s,"server":"SGAI-LNX01","status":%s,"systemd":true,"services":[' "$(sgai_json_str "$SGAI_TOOLKIT_VERSION")" "$(sgai_json_str "$(sgai_status_name "$status")")"
  sep=""
  for r in "${results[@]}"; do
    IFS=$'\037' read -r name id state sev load active sub file since <<< "$r"
    printf '%s{"name":%s,"unit":%s,"state":%s,"severity":%s,"load_state":%s,"active_state":%s,"sub_state":%s,"unit_file_state":%s,"since":%s}' "$sep" \
      "$(sgai_json_str "$name")" "$(sgai_json_str "$id")" "$(sgai_json_str "$state")" "$(sgai_json_str "$sev")" "$(sgai_json_str "$load")" "$(sgai_json_str "$active")" "$(sgai_json_str "$sub")" "$(sgai_json_str "$file")" "$(sgai_json_str "$since")"
    sep=","
  done
  printf ']}\n'
else
  printf 'SGAI-LNX01 Service Monitor (read-only) - status %s\n' "$(sgai_status_name "$status")"
  printf '  %-28s %-13s %-9s %-10s %-10s %s\n' UNIT STATE SEVERITY SUB ENABLED SINCE
  for r in "${results[@]}"; do
    IFS=$'\037' read -r name id state sev load active sub file since <<< "$r"
    printf '  %-28s %-13s %-9s %-10s %-10s %s\n' "$id" "$state" "$sev" "${sub:--}" "${file:--}" "${since:--}"
  done
fi
exit "$status"
