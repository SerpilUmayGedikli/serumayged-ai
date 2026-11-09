#!/usr/bin/env bash
# Shared safe helpers for SGAI-LNX01. Source this file; do not execute it directly.
set -o pipefail

log() { printf '[%s] %s\n' "$1" "$2" >&2; }
info() { log INFO "$*"; }
warn() { log WARN "$*"; }
error() { log ERROR "$*"; }
die() { error "$*"; exit 1; }
has_command() { command -v "$1" >/dev/null 2>&1; }
require_directory() { [[ -d "$1" ]] || die "Dizin bulunamadı: $1"; }
safe_tempdir() { mktemp -d "${TMPDIR:-/tmp}/sgai-lnx01.XXXXXX"; }
json_escape() { local s=${1//\\/\\\\}; s=${s//\"/\\\"}; s=${s//$'\n'/\\n}; printf '%s' "$s"; }
usage() { printf 'Kullanım: %s\n' "$1"; }
is_wsl() { grep -qiE '(microsoft|wsl)' /proc/sys/kernel/osrelease 2>/dev/null || [[ -n ${WSL_INTEROP:-} ]]; }
version_or_na() { has_command "$1" && "$@" 2>&1 | head -n 1 || printf 'not installed'; }
