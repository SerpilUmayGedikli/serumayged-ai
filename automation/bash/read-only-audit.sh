#!/usr/bin/env bash
set -euo pipefail
printf 'mode=audit\nhost=%s\nkernel=%s\n' "$(hostname)" "$(uname -r)"
