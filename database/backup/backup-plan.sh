#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in --help|-h) echo 'Usage: backup-plan.sh [--dry-run]'; exit 0;; ''|--dry-run) ;; *) echo 'Only --dry-run is allowed.' >&2; exit 2;; esac
echo 'DRY-RUN: pg_dump --format=custom --file <approved-encrypted-target> <database>'
echo 'No connection, backup, restore, or file creation was performed.'
