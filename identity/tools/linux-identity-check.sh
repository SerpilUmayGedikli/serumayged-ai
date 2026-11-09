#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in --help|-h) echo 'Usage: linux-identity-check.sh';exit 0;; '') ;; *) echo 'Offline only; unsupported option.' >&2;exit 2;;esac
echo 'PLANNED: no realmd, SSSD, Kerberos, PAM, NSS, sudo or SSH configuration is inspected or changed.'
