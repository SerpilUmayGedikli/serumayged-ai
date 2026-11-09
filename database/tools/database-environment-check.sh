#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
[[ -f "$root/docker/compose/database/docker-compose.yml" ]] || { echo 'Missing Compose design'; exit 2; }
echo 'PLANNED only: no PostgreSQL connection attempted.'
python3 "$root/database/tools/validate_database_design.py"
