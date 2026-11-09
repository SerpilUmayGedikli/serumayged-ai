#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
text=$(bash "$root/inventory/system-inventory.sh")
grep -q 'SGAI-LNX01 System Inventory' <<<"$text"
json=$(bash "$root/inventory/system-inventory.sh" --json)
python3 -c 'import json,sys; x=json.load(sys.stdin); assert x["server"] == "SGAI-LNX01"' <<<"$json"
bash "$root/inventory/resource-report.sh" >/dev/null
bash "$root/inventory/network-inventory.sh" >/dev/null
echo 'PASS inventory'
