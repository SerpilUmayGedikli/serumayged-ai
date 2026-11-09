#!/usr/bin/env bash
set -o pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=../scripts/common.sh
source "$base_dir/scripts/common.sh"

json=false
case "${1:-}" in --json) json=true ;; --help|-h) usage "$0 [--json]"; exit 0 ;; '') ;; *) die "Bilinmeyen seçenek: $1" ;; esac
os_name=unknown; os_version=unknown
if [[ -r /etc/os-release ]]; then . /etc/os-release; os_name=${PRETTY_NAME:-$NAME}; os_version=${VERSION_ID:-unknown}; fi
hostname_value=$(hostname 2>/dev/null || printf unknown)
kernel=$(uname -r 2>/dev/null || printf unknown); arch=$(uname -m 2>/dev/null || printf unknown)
uptime_value=$(uptime -p 2>/dev/null || printf unavailable)
cpu_model=$(lscpu 2>/dev/null | awk -F: '/Model name/{sub(/^ +/,"",$2); print $2; exit}'); cpu_model=${cpu_model:-unavailable}
cpu_count=$(getconf _NPROCESSORS_ONLN 2>/dev/null || printf unknown)
mem_total=$(free -h 2>/dev/null | awk '/^Mem:/{print $2}'); mem_avail=$(free -h 2>/dev/null | awk '/^Mem:/{print $7}'); mem_total=${mem_total:-unavailable}; mem_avail=${mem_avail:-unavailable}
root_usage=$(df -h / 2>/dev/null | awk 'NR==2{print $5}'); disk_capacity=$(df -h / 2>/dev/null | awk 'NR==2{print $2}'); root_usage=${root_usage:-unavailable}; disk_capacity=${disk_capacity:-unavailable}
ips=$(ip -o -4 addr show scope global 2>/dev/null | awk '{print $4}' | paste -sd, -); ips=${ips:-unavailable}
route=$(ip route show default 2>/dev/null | head -n1); route=${route:-unavailable}
dns=$(awk '/^nameserver/{print $2}' /etc/resolv.conf 2>/dev/null | paste -sd, -); dns=${dns:-unavailable}
git_v=$(version_or_na git --version); bash_v=$(bash --version | head -n1); python_v=$(has_command python3 && python3 --version || printf 'not installed'); docker_v=$(has_command docker && docker --version || printf 'not installed')
systemd=unavailable; [[ $(ps -p 1 -o comm= 2>/dev/null) == systemd ]] && systemd='active (PID 1)'; is_wsl && environment='WSL2' || environment='Linux/unknown'
if $json; then
 printf '{"server":"SGAI-LNX01","environment":"%s","hostname":"%s","distribution":"%s","distribution_version":"%s","kernel":"%s","architecture":"%s","current_user":"%s","uptime":"%s","cpu_model":"%s","cpu_count":"%s","memory_total":"%s","memory_available":"%s","root_usage":"%s","disk_capacity":"%s","ip_addresses":"%s","default_route":"%s","dns":"%s","git":"%s","bash":"%s","python":"%s","docker":"%s","systemd":"%s"}\n' \
 "$(json_escape "$environment")" "$(json_escape "$hostname_value")" "$(json_escape "$os_name")" "$(json_escape "$os_version")" "$(json_escape "$kernel")" "$(json_escape "$arch")" "$(json_escape "${USER:-unknown}")" "$(json_escape "$uptime_value")" "$(json_escape "$cpu_model")" "$cpu_count" "$mem_total" "$mem_avail" "$root_usage" "$disk_capacity" "$ips" "$(json_escape "$route")" "$dns" "$(json_escape "$git_v")" "$(json_escape "$bash_v")" "$(json_escape "$python_v")" "$(json_escape "$docker_v")" "$systemd"
else
 cat <<EOF
SERUMAYGED AI – SGAI-LNX01 System Inventory
Environment: $environment | Hostname: $hostname_value
Distribution: $os_name ($os_version) | Kernel: $kernel | Architecture: $arch
User: ${USER:-unknown} | Uptime: $uptime_value
CPU: $cpu_model ($cpu_count logical CPUs)
Memory: total $mem_total; available $mem_avail
Root filesystem: $root_usage used of $disk_capacity
IPs: $ips | Default route: $route | DNS: $dns
Git: $git_v
Bash: $bash_v
Python: $python_v | Docker: $docker_v | systemd: $systemd
EOF
fi
