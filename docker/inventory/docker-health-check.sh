#!/usr/bin/env bash
set -o pipefail
json=false; case "${1:-}" in --json) json=true;; --help|-h) echo "Usage: $0 [--json]"; exit 0;; '') ;; *) echo "Unknown option" >&2; exit 2;; esac
command -v docker >/dev/null 2>&1 || { echo 'Docker CLI bulunamadı.' >&2; exit 2; }
context=$(docker context show 2>&1); code=$?
if [[ $code -eq 0 ]]; then version=$(docker version --format '{{json .}}' 2>&1); code=$?; else version=null; fi
status=ok; [[ $code -ne 0 ]] && status=warning
if $json; then printf '{"server":"SGAI-LNX01","context":"%s","engine_reachable":%s,"status":"%s"}\n' "$context" "$([[ $code -eq 0 ]] && echo true || echo false)" "$status"; else printf 'SGAI-LNX01 Docker health: context=%s engine=%s\n' "$context" "$status"; fi
exit "$([[ $code -eq 0 ]] && echo 0 || echo 1)"
