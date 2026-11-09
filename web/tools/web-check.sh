#!/usr/bin/env bash
set -o pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); config="$root/nginx/nginx.conf"
case "${1:-}" in --inventory|'') printf 'Nginx config: %s\n' "$config"; [[ -f $config ]] && echo 'config: present' || echo 'config: missing'; command -v nginx >/dev/null && nginx -v 2>&1 || echo 'nginx binary: not installed (no runtime validation performed)' ;;
 --test) command -v nginx >/dev/null || { echo 'nginx binary unavailable; cannot run nginx -t' >&2; exit 2; }; nginx -t -c "$config" -p "$root/nginx" ;;
 --http) [[ -n ${2:-} ]] || { echo 'Usage: --http URL' >&2; exit 2; }; curl --fail --head --max-time 5 "$2" ;;
 --dns) [[ -n ${2:-} ]] || { echo 'Usage: --dns NAME' >&2; exit 2; }; getent hosts "$2" ;;
 --port) [[ -n ${2:-} ]] || { echo 'Usage: --port PORT' >&2; exit 2; }; command -v ss >/dev/null && ss -ltn "sport = :$2" || exit 2 ;;
 --json) python3 - <<PY
import json,os,shutil
print(json.dumps({'server':'SGAI-WEB01','mode':'read-only','config_present':os.path.isfile('$config'),'nginx_installed':bool(shutil.which('nginx'))}))
PY
 ;;
 --help|-h) echo 'Usage: web-check.sh [--inventory|--test|--http URL|--dns NAME|--port PORT|--json]' ;;
 *) echo 'Unknown option' >&2; exit 2;; esac
