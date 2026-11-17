#!/usr/bin/env bash
# SGAI-LNX01 server health report (read-only). Reads /proc, /etc/os-release, uname and df; changes nothing.
set -uo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=common.sh
source "$base_dir/scripts/common.sh"

help() {
  cat <<'EOF'
Usage: server_health.sh [--json] [--show-hostname] [--disk-warning N] [--disk-critical N]
       server_health.sh --help | --version

Read-only health report for SGAI-LNX01: uptime, load average, CPU, memory, swap, filesystems,
operating system and kernel. Nothing is written; the real hostname is hidden unless --show-hostname.

  --json             print one JSON object instead of the text report
  --show-hostname    include the real hostname (default: hidden, reported as "hidden")
  --disk-warning N   filesystem usage percent for WARNING (default 85)
  --disk-critical N  filesystem usage percent for CRITICAL (default 95)

Exit codes: 0 OK, 1 WARNING, 2 CRITICAL, 3 UNKNOWN, 64 usage error, 69 missing command.
Memory: WARNING below 15 % available, CRITICAL below 5 %. Load: WARNING above 2 x CPU count.
EOF
}

json=false show_hostname=false disk_warn=85 disk_crit=95
while (( $# )); do
  case $1 in
    --json) json=true ;;
    --show-hostname) show_hostname=true ;;
    --disk-warning) sgai_need_value "$1" "${2:-}"; disk_warn=$2; shift ;;
    --disk-critical) sgai_need_value "$1" "${2:-}"; disk_crit=$2; shift ;;
    -h|--help) help; exit 0 ;;
    --version) sgai_print_version; exit 0 ;;
    *) sgai_usage_error "unknown option: $1" ;;
  esac
  shift
done
sgai_require_percent --disk-warning "$disk_warn"; sgai_require_percent --disk-critical "$disk_crit"
(( 10#$disk_warn < 10#$disk_crit )) || sgai_usage_error "--disk-warning must be lower than --disk-critical"
sgai_require_cmd awk df uname

meminfo="$SGAI_PROC_DIR/meminfo"
[[ -r $meminfo ]] || sgai_die "$SGAI_EXIT_UNKNOWN" "cannot read $meminfo (not a Linux /proc?)"
kib() { awk -v k="$1:" '$1 == k { print $2; exit }' "$meminfo"; }
mem_total_kib=$(kib MemTotal); mem_avail_kib=$(kib MemAvailable)
swap_total_kib=$(kib SwapTotal); swap_free_kib=$(kib SwapFree)
if [[ -z $mem_avail_kib ]]; then   # kernels without MemAvailable: free + page cache (approximation)
  mem_free_kib=$(kib MemFree); mem_cached_kib=$(kib Cached); mem_avail_kib=$(( ${mem_free_kib:-0} + ${mem_cached_kib:-0} ))
fi
mem_total_mib=$(( ${mem_total_kib:-0} / 1024 )); mem_avail_mib=$(( ${mem_avail_kib:-0} / 1024 ))
swap_total_mib=$(( ${swap_total_kib:-0} / 1024 )); swap_used_mib=$(( (${swap_total_kib:-0} - ${swap_free_kib:-0}) / 1024 ))
mem_avail_pct=$(( mem_total_mib > 0 ? mem_avail_mib * 100 / mem_total_mib : 0 ))

uptime_s=$(awk '{ printf "%d", $1 }' "$SGAI_PROC_DIR/uptime" 2>/dev/null); uptime_s=${uptime_s:-0}
uptime_h=$(printf '%dd %dh %dm' $(( uptime_s / 86400 )) $(( uptime_s % 86400 / 3600 )) $(( uptime_s % 3600 / 60 )))
read -r load1 load5 load15 _ 2>/dev/null < "$SGAI_PROC_DIR/loadavg" || { load1=0; load5=0; load15=0; }
cpu_count=$(awk '/^processor[[:space:]]*:/ { n++ } END { print n + 0 }' "$SGAI_PROC_DIR/cpuinfo" 2>/dev/null)
(( cpu_count > 0 )) || cpu_count=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)
cpu_model=$(awk -F: '/^model name/ { sub(/^[ \t]+/, "", $2); print $2; exit }' "$SGAI_PROC_DIR/cpuinfo" 2>/dev/null)
cpu_model=${cpu_model:-unknown}

os_name=unknown os_version=unknown
if [[ -r $SGAI_OS_RELEASE ]]; then
  os_name=$(awk -F= '$1 == "PRETTY_NAME" { gsub(/^"|"$/, "", $2); print $2 }' "$SGAI_OS_RELEASE")
  os_version=$(awk -F= '$1 == "VERSION_ID" { gsub(/^"|"$/, "", $2); print $2 }' "$SGAI_OS_RELEASE")
fi
kernel=$(uname -r 2>/dev/null || echo unknown)
host=hidden; $show_hostname && host=$(uname -n 2>/dev/null || echo unknown)

# Filesystems: POSIX df with type (GNU df -PT); mount points may contain spaces (fields 7..NF).
df_out=$(df -PT 2>/dev/null) || df_out=""
fs_rows=$(printf '%s\n' "$df_out" | awk 'NR > 1 && $2 !~ /^(tmpfs|devtmpfs|squashfs|overlay|proc|sysfs|cgroup2?|devpts|mqueue|debugfs|tracefs|fusectl|securityfs|pstore|bpf|autofs|hugetlbfs|configfs|ramfs|nsfs)$/ {
  mp = $7; for (i = 8; i <= NF; i++) mp = mp " " $i; pct = $6; sub(/%/, "", pct)
  printf "%s\037%s\037%d\037%d\037%d\037%s\n", $1, $2, $3 / 1024, $4 / 1024, $5 / 1024, pct "\037" mp }')

status=$SGAI_EXIT_OK findings=()
add() { sgai_note_severity "$1"; findings+=("$1|$2"); }
if (( mem_avail_pct < 5 )); then add CRITICAL "available memory ${mem_avail_pct}% (< 5%)"
elif (( mem_avail_pct < 15 )); then add WARNING "available memory ${mem_avail_pct}% (< 15%)"; fi
if awk -v l="$load1" -v c="$cpu_count" 'BEGIN { exit !(l > 2 * c) }'; then add WARNING "load average $load1 above 2 x $cpu_count CPUs"; fi
while IFS=$'\037' read -r dev type size used avail pct mp; do
  [[ -n ${dev:-} && $pct =~ ^[0-9]+$ ]] || continue
  if (( pct >= 10#$disk_crit )); then add CRITICAL "filesystem $mp at ${pct}% (>= ${disk_crit}%)"
  elif (( pct >= 10#$disk_warn )); then add WARNING "filesystem $mp at ${pct}% (>= ${disk_warn}%)"; fi
done <<< "$fs_rows"
[[ -n $fs_rows ]] || add UNKNOWN "no filesystem information (df unavailable)"
status=$SGAI_WORST

if $json; then
  {
    printf '{"tool":"server_health","version":%s,"server":"SGAI-LNX01","status":%s,' "$(sgai_json_str "$SGAI_TOOLKIT_VERSION")" "$(sgai_json_str "$(sgai_status_name "$status")")"
    printf '"hostname":%s,"os":{"name":%s,"version":%s,"kernel":%s},' "$(sgai_json_str "$host")" "$(sgai_json_str "$os_name")" "$(sgai_json_str "$os_version")" "$(sgai_json_str "$kernel")"
    printf '"uptime_seconds":%s,"load_average":[%s,%s,%s],' "$(sgai_json_num "$uptime_s")" "$(sgai_json_num "$load1")" "$(sgai_json_num "$load5")" "$(sgai_json_num "$load15")"
    printf '"cpu":{"model":%s,"logical_count":%s},' "$(sgai_json_str "$cpu_model")" "$(sgai_json_num "$cpu_count")"
    printf '"memory_mib":{"total":%s,"available":%s,"available_percent":%s},' "$mem_total_mib" "$mem_avail_mib" "$mem_avail_pct"
    printf '"swap_mib":{"total":%s,"used":%s},"filesystems":[' "$swap_total_mib" "$swap_used_mib"
    sep=""
    while IFS=$'\037' read -r dev type size used avail pct mp; do
      [[ -n ${dev:-} ]] || continue
      printf '%s{"device":%s,"type":%s,"size_mib":%s,"used_mib":%s,"available_mib":%s,"used_percent":%s,"mount":%s}' "$sep" \
        "$(sgai_json_str "$dev")" "$(sgai_json_str "$type")" "$(sgai_json_num "$size")" "$(sgai_json_num "$used")" "$(sgai_json_num "$avail")" "$(sgai_json_num "$pct")" "$(sgai_json_str "$mp")"
      sep=","
    done <<< "$fs_rows"
    printf '],"findings":['
    sep=""
    for f in "${findings[@]+"${findings[@]}"}"; do printf '%s{"severity":%s,"message":%s}' "$sep" "$(sgai_json_str "${f%%|*}")" "$(sgai_json_str "${f#*|}")"; sep=","; done
    printf ']}\n'
  }
else
  printf 'SERUMAYGED AI - SGAI-LNX01 Server Health (read-only)\n'
  printf 'Status: %s\n' "$(sgai_status_name "$status")"
  printf 'Host: %s | OS: %s (%s) | Kernel: %s\n' "$host" "$os_name" "$os_version" "$kernel"
  printf 'Uptime: %s | Load average: %s %s %s\n' "$uptime_h" "$load1" "$load5" "$load15"
  printf 'CPU: %s (%s logical)\n' "$cpu_model" "$cpu_count"
  printf 'Memory: %s MiB available of %s MiB (%s%%) | Swap: %s MiB used of %s MiB\n' "$mem_avail_mib" "$mem_total_mib" "$mem_avail_pct" "$swap_used_mib" "$swap_total_mib"
  printf 'Filesystems:\n'
  if [[ -n $fs_rows ]]; then
    printf '  %-24s %-8s %10s %10s %10s %5s  %s\n' DEVICE TYPE SIZE_MiB USED_MiB AVAIL_MiB USE% MOUNT
    while IFS=$'\037' read -r dev type size used avail pct mp; do
      [[ -n ${dev:-} ]] && printf '  %-24s %-8s %10s %10s %10s %4s%%  %s\n' "$dev" "$type" "$size" "$used" "$avail" "$pct" "$mp"
    done <<< "$fs_rows"
  else printf '  unavailable\n'; fi
  printf 'Findings:\n'
  if (( ${#findings[@]} )); then for f in "${findings[@]}"; do printf '  [%s] %s\n' "${f%%|*}" "${f#*|}"; done; else printf '  none\n'; fi
fi
exit "$status"
