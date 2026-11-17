#!/usr/bin/env bash
# SGAI-LNX01 service recovery PLANNER. Dry-run only: it reads unit states and prints a plan.
# It never runs systemctl start/stop/restart/reset-failed/enable/disable; executing a plan is out of scope
# for Phase 21.21 and needs an allowlist and a separate user approval in a later phase.
set -uo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=common.sh
source "$base_dir/scripts/common.sh"

help() {
  cat <<'EOF'
Usage: service_recovery.sh --failed [--json]
       service_recovery.sh [--json] UNIT [UNIT...]
       service_recovery.sh --help | --version

Builds a recovery PLAN (dry-run) for failed units: current state, log commands to inspect,
checks to perform and the recovery commands an operator could run after review. Commands are
printed, never executed. Only `systemctl show` and `systemctl list-units --state=failed` are used.

Exit codes: 0 no failed unit, 1 plan produced for at least one failed/inactive unit,
3 systemd not available, 64 usage error.
EOF
}

json=false failed_mode=false units=()
while (( $# )); do
  case $1 in
    --failed) failed_mode=true ;;
    --json) json=true ;;
    -h|--help) help; exit 0 ;;
    --version) sgai_print_version; exit 0 ;;
    --) shift; units+=("$@"); break ;;
    -*) sgai_usage_error "unknown option: $1" ;;
    *) units+=("$1") ;;
  esac
  shift
done
$failed_mode && (( ${#units[@]} )) && sgai_usage_error "use either --failed or unit names, not both"
$failed_mode || (( ${#units[@]} )) || sgai_usage_error "--failed or at least one unit name is required"
for u in "${units[@]+"${units[@]}"}"; do sgai_valid_unit "$u" || sgai_usage_error "invalid unit name: '$u'"; done

if ! sgai_systemd_available; then
  if $json; then printf '{"tool":"service_recovery","version":%s,"mode":"dry-run","status":"UNKNOWN","systemd":false,"plans":[]}\n' "$(sgai_json_str "$SGAI_TOOLKIT_VERSION")"
  else printf 'SGAI-LNX01 Service Recovery Planner (dry-run): systemd is not available; no plan produced.\n'; fi
  exit "$SGAI_EXIT_UNKNOWN"
fi

if $failed_mode; then
  mapfile -t units < <(systemctl list-units --state=failed --no-legend --plain --no-pager 2>/dev/null | awk '{ print $1 }' | grep -E '^[A-Za-z0-9@._:\\-]+$')
fi

# Unit-specific configuration checks (read-only test commands an operator may run before a restart).
config_check() {
  case ${1%.service} in
    nginx) echo "sudo nginx -t" ;;
    ssh|sshd) echo "sudo sshd -t" ;;
    apache2|httpd) echo "sudo apachectl configtest" ;;
    postgresql*) echo "pg_lsclusters    # then inspect the cluster log under /var/log/postgresql/" ;;
    docker) echo "docker info    # SGAI architecture: Docker Desktop is the only engine; do not start a second engine in WSL" ;;
    cron) echo "sudo grep -rE '^[^#]' /etc/cron.d /etc/crontab    # look for syntax errors" ;;
    *) echo "systemctl cat $1    # review the unit file and its drop-ins" ;;
  esac
}

plans=()
for u in "${units[@]+"${units[@]}"}"; do
  props=$(systemctl show "$u" --no-pager --property=Id,LoadState,ActiveState,SubState,Result,ExecMainStatus,NRestarts,StateChangeTimestamp 2>/dev/null) || props=""
  get() { printf '%s\n' "$props" | awk -F= -v k="$1" '$1 == k { sub(/^[^=]*=/, ""); print; exit }'; }
  id=$(get Id); id=${id:-$u}; load=$(get LoadState); active=$(get ActiveState); sub=$(get SubState)
  result=$(get Result); code=$(get ExecMainStatus); restarts=$(get NRestarts); since=$(get StateChangeTimestamp)
  if [[ -z $props || $load == not-found ]]; then
    plans+=("$id"$'\037'"not-found"$'\037'"-"$'\037'"-"$'\037'"-"$'\037'"-"$'\037'"-"$'\037'"none (unit not installed)")
    sgai_note_severity WARNING; continue
  fi
  [[ $active == active ]] && { plans+=("$id"$'\037'"active"$'\037'"$sub"$'\037'"$result"$'\037'"$code"$'\037'"$restarts"$'\037'"$since"$'\037'"none (unit is active)"); continue; }
  sgai_note_severity WARNING
  plans+=("$id"$'\037'"$active"$'\037'"$sub"$'\037'"$result"$'\037'"$code"$'\037'"$restarts"$'\037'"$since"$'\037'"PLAN")
done
status=$SGAI_WORST

steps_for() {   # prints the plan steps for one unit, one per line: kind|command
  local id=$1
  printf 'inspect|systemctl status %s --no-pager\n' "$id"
  printf 'inspect|journalctl -u %s -b -n 100 --no-pager\n' "$id"
  printf 'inspect|journalctl -u %s -p err..alert --since "1 hour ago" --no-pager\n' "$id"
  printf 'check|%s\n' "$(config_check "$id")"
  printf 'check|systemctl list-dependencies %s --no-pager\n' "$id"
  printf 'check|df -h / && free -m    # disk full or memory pressure are common causes\n'
  printf 'proposed (NOT executed; needs review and approval)|sudo systemctl restart %s\n' "$id"
  printf 'proposed (NOT executed; needs review and approval)|systemctl is-active %s && journalctl -u %s -n 20 --no-pager\n' "$id" "$id"
}

if $json; then
  printf '{"tool":"service_recovery","version":%s,"mode":"dry-run","executed_commands":[],"status":%s,"systemd":true,"plans":[' "$(sgai_json_str "$SGAI_TOOLKIT_VERSION")" "$(sgai_json_str "$(sgai_status_name "$status")")"
  sep=""
  for p in "${plans[@]+"${plans[@]}"}"; do
    IFS=$'\037' read -r id active sub result code restarts since action <<< "$p"
    printf '%s{"unit":%s,"active_state":%s,"sub_state":%s,"result":%s,"exit_status":%s,"restarts":%s,"since":%s,"steps":[' "$sep" \
      "$(sgai_json_str "$id")" "$(sgai_json_str "$active")" "$(sgai_json_str "$sub")" "$(sgai_json_str "$result")" "$(sgai_json_str "$code")" "$(sgai_json_str "$restarts")" "$(sgai_json_str "$since")"
    if [[ $action == PLAN ]]; then
      ssep=""
      while IFS='|' read -r kind cmd; do printf '%s{"kind":%s,"command":%s}' "$ssep" "$(sgai_json_str "$kind")" "$(sgai_json_str "$cmd")"; ssep=","; done < <(steps_for "$id")
    fi
    printf '],"note":%s}' "$(sgai_json_str "$([[ $action == PLAN ]] && echo "plan only; nothing was executed" || echo "$action")")"
    sep=","
  done
  printf ']}\n'
else
  printf 'SGAI-LNX01 Service Recovery Planner - DRY-RUN (no command below has been executed)\n'
  (( ${#plans[@]} )) || printf 'No failed units found.\n'
  for p in "${plans[@]+"${plans[@]}"}"; do
    IFS=$'\037' read -r id active sub result code restarts since action <<< "$p"
    printf '\nUnit %s: %s/%s (result %s, exit status %s, restarts %s, since %s)\n' "$id" "$active" "$sub" "$result" "$code" "$restarts" "$since"
    if [[ $action == PLAN ]]; then
      while IFS='|' read -r kind cmd; do printf '  [%s] %s\n' "$kind" "$cmd"; done < <(steps_for "$id")
    else printf '  %s\n' "$action"; fi
  done
fi
exit "$status"
