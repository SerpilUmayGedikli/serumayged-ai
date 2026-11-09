#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
bash "$root/users/user-management.sh" validate sgai_devops | grep -qx valid
if bash "$root/users/user-management.sh" validate 'bad name'; then echo 'invalid name accepted' >&2; exit 1; fi
bash "$root/users/user-management.sh" propose-user sgai_ai | grep -q 'DRY-RUN'
bash "$root/users/group-management.sh" propose-membership sgai_ai sgai_ai | grep -q 'DRY-RUN'
echo 'PASS users (no accounts modified)'
