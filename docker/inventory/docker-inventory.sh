#!/usr/bin/env bash
set -o pipefail
json=false; case "${1:-}" in --json) json=true;; --help|-h) echo "Usage: $0 [--json]"; exit 0;; '') ;; *) echo "Unknown option" >&2; exit 2;; esac
command -v docker >/dev/null 2>&1 || { echo 'Docker CLI bulunamadı.' >&2; exit 2; }
context=$(docker context show 2>&1) || { echo "Docker context okunamadı: $context" >&2; exit 2; }
if $json; then
 printf '{"server":"SGAI-LNX01","context":"%s","version":%s}\n' "$context" "$(docker version --format '{{json .}}' 2>/dev/null || printf 'null')"
else
 printf 'SGAI-LNX01 Docker Inventory (read-only)\nContext: %s\n' "$context"
 docker version --format '{{json .}}' || true
 docker compose version || true
 for item in 'containers:ps -a' 'images:image ls' 'volumes:volume ls' 'networks:network ls'; do label=${item%%:*}; args=${item#*:}; echo "=== $label ==="; docker $args --format '{{json .}}' || true; done
 echo '=== resources ==='; docker stats --no-stream --format '{{json .}}' || true
fi
