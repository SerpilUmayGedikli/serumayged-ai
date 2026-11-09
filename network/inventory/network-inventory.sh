#!/usr/bin/env bash
set -o pipefail
json=false; probe=false
for arg in "$@"; do case "$arg" in --json) json=true;; --probe) probe=true;; --help|-h) echo "Usage: $0 [--json] [--probe]"; exit 0;; *) echo "Unknown option: $arg" >&2; exit 2;; esac; done
command -v ip >/dev/null 2>&1 || { echo 'ip utility unavailable' >&2; exit 2; }
interfaces=$(ip -brief address 2>&1); routes=$(ip route 2>&1); dns=$(sed -n '/^nameserver/p;/^search/p' /etc/resolv.conf 2>&1); ports=$(command -v ss >/dev/null && ss -lntu 2>&1 || echo 'ss unavailable')
gateway=$(ip route show default 2>/dev/null | awk 'NR==1{print $3}')
dns_result=skipped; gateway_result=skipped
if $probe; then command -v getent >/dev/null && getent hosts example.com >/dev/null 2>&1 && dns_result=reachable || dns_result=failed; [[ -n $gateway ]] && command -v ping >/dev/null && ping -c 1 -W 1 "$gateway" >/dev/null 2>&1 && gateway_result=reachable || gateway_result=failed; fi
if $json; then python3 - <<PY
import json
print(json.dumps({'mode':'read-only','probe_enabled':$($probe && echo True || echo False),'interfaces':'''$interfaces''','routes':'''$routes''','dns':'''$dns''','listening_ports':'''$ports''','gateway':'''$gateway''','dns_probe':'$dns_result','gateway_probe':'$gateway_result'}, indent=2))
PY
else printf 'Read-only network inventory\nInterfaces:\n%s\nRoutes:\n%s\nDNS:\n%s\nListening ports:\n%s\nProbes: DNS=%s gateway=%s\n' "$interfaces" "$routes" "$dns" "$ports" "$dns_result" "$gateway_result"; fi
