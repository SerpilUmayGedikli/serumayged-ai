#!/usr/bin/env bash
# SGAI-LNX01 log analyzer (read-only). Reads one log file or journald output; never modifies, deletes or sends logs.
set -uo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=common.sh
source "$base_dir/scripts/common.sh"

help() {
  cat <<'EOF'
Usage: log_analyzer.sh --file FILE [--since TIME] [--until TIME] [--top N] [--json]
       log_analyzer.sh --journal [--unit UNIT] [--since TIME] [--until TIME] [--top N] [--json]
       log_analyzer.sh --help | --version

Counts CRITICAL, ERROR and WARNING lines (WARN and WARNING are one level), lists the most frequent
messages and summarises errors per service (syslog "program[pid]:" prefix). Password-, token- and
key-like values are masked in every printed message. The input is only read.

  --file FILE   log file to analyse (must be readable)
  --journal     read `journalctl -o short-iso` instead (needs journalctl; --unit limits to one unit)
  --since TIME  keep lines with an ISO timestamp >= TIME ("YYYY-MM-DD" or "YYYY-MM-DD HH:MM:SS")
  --until TIME  keep lines with an ISO timestamp <= TIME; with a filter, lines without an ISO
                timestamp are excluded and counted as "untimed"
  --top N       number of frequent messages to show (default 5, max 50)

Exit codes: 0 no warnings/errors, 1 warnings only, 2 errors or critical lines, 64 usage error,
66 file missing or unreadable, 69 journalctl missing.
EOF
}

file="" journal=false unit="" since="" until="" top=5 json=false
while (( $# )); do
  case $1 in
    --file) sgai_need_value "$1" "${2:-}"; file=$2; shift ;;
    --journal) journal=true ;;
    --unit) sgai_need_value "$1" "${2:-}"; unit=$2; shift ;;
    --since) sgai_need_value "$1" "${2:-}"; since=$2; shift ;;
    --until) sgai_need_value "$1" "${2:-}"; until=$2; shift ;;
    --top) sgai_need_value "$1" "${2:-}"; top=$2; shift ;;
    --json) json=true ;;
    -h|--help) help; exit 0 ;;
    --version) sgai_print_version; exit 0 ;;
    *) sgai_usage_error "unknown option: $1" ;;
  esac
  shift
done
ts_re='^[0-9]{4}-[0-9]{2}-[0-9]{2}([ T][0-9]{2}:[0-9]{2}(:[0-9]{2})?)?$'
[[ -z $since || $since =~ $ts_re ]] || sgai_usage_error "--since must look like YYYY-MM-DD[ HH:MM[:SS]] (got '$since')"
[[ -z $until || $until =~ $ts_re ]] || sgai_usage_error "--until must look like YYYY-MM-DD[ HH:MM[:SS]] (got '$until')"
sgai_is_uint "$top" && (( 10#$top >= 1 && 10#$top <= 50 )) || sgai_usage_error "--top must be an integer between 1 and 50"
if $journal; then
  [[ -z $file ]] || sgai_usage_error "use either --file or --journal, not both"
  [[ -z $unit ]] || sgai_valid_unit "$unit" || sgai_usage_error "invalid unit name: '$unit'"
  sgai_require_cmd journalctl
  source_label="journal${unit:+:$unit}"
else
  [[ -n $file ]] || sgai_usage_error "--file FILE or --journal is required"
  [[ -n $unit ]] && sgai_usage_error "--unit is only valid with --journal"
  [[ -e $file ]] || sgai_die "$SGAI_EXIT_NOINPUT" "log file not found: $file"
  [[ -f $file && -r $file ]] || sgai_die "$SGAI_EXIT_NOINPUT" "log file is not a readable regular file: $file"
  source_label=$file
fi
sgai_require_cmd awk sed sort

read_input() {
  if $journal; then
    local args=(--no-pager -o short-iso)
    [[ -n $unit ]] && args+=(-u "$unit")
    [[ -n $since ]] && args+=(--since "$since")
    [[ -n $until ]] && args+=(--until "$until")
    journalctl "${args[@]}" 2>/dev/null
  else
    cat -- "$file"
  fi
}

# Normalise "T" separators so that ISO timestamps compare as strings; untimed lines are tagged.
analysis=$(read_input | sgai_mask_secrets | awk -v since="${since/T/ }" -v until="${until/T/ }" -v top="$top" '
  function level(line,   u) {
    u = toupper(line)
    if (u ~ /(^|[^A-Z])(CRIT|CRITICAL|FATAL|EMERG|ALERT)([^A-Z]|$)/) return "CRITICAL"
    if (u ~ /(^|[^A-Z])(ERR|ERROR|FAILED|FAILURE)([^A-Z]|$)/) return "ERROR"
    if (u ~ /(^|[^A-Z])(WARN|WARNING)([^A-Z]|$)/) return "WARNING"
    return ""
  }
  {
    total++
    line = $0
    ts = ""
    if (match(line, /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]([ T][0-9][0-9]:[0-9][0-9](:[0-9][0-9])?)?/)) { ts = substr(line, 1, RLENGTH); gsub(/T/, " ", ts) }
    if (since != "" || until != "") {
      if (ts == "") { untimed++; next }
      if (since != "" && substr(ts, 1, length(since)) < since) { filtered++; next }
      if (until != "" && substr(ts, 1, length(until)) > until) { filtered++; next }
    }
    kept++
    lv = level(line)
    if (lv == "") next
    count[lv]++
    msg = line
    sub(/^[0-9-]+[ T][0-9:.,]+([+-][0-9:]+|Z)?[ ]+/, "", msg)                      # ISO timestamp
    sub(/^[A-Z][a-z][a-z] +[0-9]+ [0-9:]+ +/, "", msg)                              # syslog timestamp
    svc = "-"
    if (match(msg, /^[^ ]+ [A-Za-z0-9_.\/-]+(\[[0-9]+\])?:/)) {                       # "host program[pid]:"
      prog = substr(msg, 1, RLENGTH - 1); sub(/^[^ ]+ /, "", prog); sub(/\[[0-9]+\]$/, "", prog); svc = prog
      msg = substr(msg, RLENGTH + 2)
    }
    if (lv != "WARNING") per_svc[svc]++
    norm = msg; gsub(/[0-9]+/, "N", norm); gsub(/[ \t]+/, " ", norm); sub(/^ /, "", norm)
    if (length(norm) > 160) norm = substr(norm, 1, 160) "..."
    freq[norm]++
  }
  END {
    printf "TOTAL\037%d\nKEPT\037%d\nUNTIMED\037%d\nFILTERED\037%d\n", total, kept, untimed, filtered
    printf "LEVEL\037CRITICAL\037%d\nLEVEL\037ERROR\037%d\nLEVEL\037WARNING\037%d\n", count["CRITICAL"], count["ERROR"], count["WARNING"]
    n = 0; for (m in freq) { n++; keys[n] = m }
    for (i = 1; i <= n; i++) for (j = i + 1; j <= n; j++) if (freq[keys[j]] > freq[keys[i]] || (freq[keys[j]] == freq[keys[i]] && keys[j] < keys[i])) { t = keys[i]; keys[i] = keys[j]; keys[j] = t }
    for (i = 1; i <= n && i <= top; i++) printf "TOP\037%d\037%s\n", freq[keys[i]], keys[i]
    for (s in per_svc) printf "SVC\037%d\037%s\n", per_svc[s], s
  }')
rc=$?
(( rc == 0 )) || sgai_die "$SGAI_EXIT_NOINPUT" "could not read input ($source_label)"

val() { awk -F'\037' -v k="$1" '$1 == k { print $2; exit }' <<< "$analysis"; }
lvl() { awk -F'\037' -v k="$1" '$1 == "LEVEL" && $2 == k { print $3; exit }' <<< "$analysis"; }
total=$(val TOTAL); kept=$(val KEPT); untimed=$(val UNTIMED); filtered=$(val FILTERED)
n_crit=$(lvl CRITICAL); n_err=$(lvl ERROR); n_warn=$(lvl WARNING)
mapfile -t tops < <(awk -F'\037' '$1 == "TOP" { print $2 "\037" $3 }' <<< "$analysis")
mapfile -t svcs < <(awk -F'\037' '$1 == "SVC" { print $2 "\037" $3 }' <<< "$analysis" | sort -t $'\037' -k1,1nr -k2,2)

if (( n_crit + n_err > 0 )); then status=$SGAI_EXIT_CRITICAL; elif (( n_warn > 0 )); then status=$SGAI_EXIT_WARNING; else status=$SGAI_EXIT_OK; fi

if $json; then
  printf '{"tool":"log_analyzer","version":%s,"server":"SGAI-LNX01","status":%s,"source":%s,"filter":{"since":%s,"until":%s},' \
    "$(sgai_json_str "$SGAI_TOOLKIT_VERSION")" "$(sgai_json_str "$(sgai_status_name "$status")")" "$(sgai_json_str "$source_label")" "$(sgai_json_str "$since")" "$(sgai_json_str "$until")"
  printf '"lines":{"total":%s,"analysed":%s,"untimed_excluded":%s,"outside_range":%s},"levels":{"CRITICAL":%s,"ERROR":%s,"WARNING":%s},"top_messages":[' \
    "${total:-0}" "${kept:-0}" "${untimed:-0}" "${filtered:-0}" "${n_crit:-0}" "${n_err:-0}" "${n_warn:-0}"
  sep=""; for t in "${tops[@]+"${tops[@]}"}"; do printf '%s{"count":%s,"message":%s}' "$sep" "${t%%$'\037'*}" "$(sgai_json_str "${t#*$'\037'}")"; sep=","; done
  printf '],"errors_by_service":['
  sep=""; for s in "${svcs[@]+"${svcs[@]}"}"; do printf '%s{"service":%s,"count":%s}' "$sep" "$(sgai_json_str "${s#*$'\037'}")" "${s%%$'\037'*}"; sep=","; done
  printf ']}\n'
else
  printf 'SGAI-LNX01 Log Analyzer (read-only; secrets masked) - status %s\n' "$(sgai_status_name "$status")"
  printf 'Source: %s | lines %s, analysed %s' "$source_label" "${total:-0}" "${kept:-0}"
  [[ -n $since$until ]] && printf ', outside range %s, untimed excluded %s' "${filtered:-0}" "${untimed:-0}"
  printf '\nLevels: CRITICAL %s | ERROR %s | WARNING %s\n' "${n_crit:-0}" "${n_err:-0}" "${n_warn:-0}"
  (( ${total:-0} == 0 )) && printf 'The input is empty.\n'
  printf 'Most frequent messages (digits normalised to N):\n'
  if (( ${#tops[@]} )); then for t in "${tops[@]}"; do printf '  %5s  %s\n' "${t%%$'\037'*}" "${t#*$'\037'}"; done; else printf '  none\n'; fi
  printf 'Errors/critical by service:\n'
  if (( ${#svcs[@]} )); then for s in "${svcs[@]}"; do printf '  %5s  %s\n' "${s%%$'\037'*}" "${s#*$'\037'}"; done; else printf '  none\n'; fi
fi
exit "$status"
