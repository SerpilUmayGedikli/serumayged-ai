#!/usr/bin/env bash
# SGAI-LNX01 certificate checker (read-only). Local PEM/CRT files by default; remote checks need --remote explicitly.
set -uo pipefail
base_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=common.sh
source "$base_dir/scripts/common.sh"

help() {
  cat <<'EOF'
Usage: ssl_checker.sh --file CERT [--file CERT]... [--warning-days N] [--critical-days N] [--json]
       ssl_checker.sh --remote HOST[:PORT] [--servername NAME] [--warning-days N] [--critical-days N] [--json]
       ssl_checker.sh --help | --version

Reads X.509 certificates (PEM or DER) and reports subject, issuer, notBefore, notAfter and the days left.
Only public certificate data is read; private keys are never needed or opened.
A network connection is made only with the explicit --remote option (10 s timeout, no data sent).

  --warning-days N   WARNING when fewer than N days are left (default 30)
  --critical-days N  CRITICAL when fewer than N days are left (default 7); expired = CRITICAL
Exit codes: 0 OK, 1 WARNING, 2 CRITICAL (expired, expiring or not yet valid), 64 usage error,
66 certificate file missing or unparsable, 69 openssl/date missing.
EOF
}

files=() remote="" servername="" warn_days=30 crit_days=7 json=false
while (( $# )); do
  case $1 in
    --file) [[ -n ${2:-} ]] || sgai_usage_error "option --file needs a value"; files+=("$2"); shift ;;
    --remote) sgai_need_value "$1" "${2:-}"; remote=$2; shift ;;
    --servername) sgai_need_value "$1" "${2:-}"; servername=$2; shift ;;
    --warning-days) sgai_need_value "$1" "${2:-}"; warn_days=$2; shift ;;
    --critical-days) sgai_need_value "$1" "${2:-}"; crit_days=$2; shift ;;
    --json) json=true ;;
    -h|--help) help; exit 0 ;;
    --version) sgai_print_version; exit 0 ;;
    *) sgai_usage_error "unknown option: $1" ;;
  esac
  shift
done
sgai_is_uint "$warn_days" && sgai_is_uint "$crit_days" || sgai_usage_error "--warning-days and --critical-days must be non-negative integers"
(( 10#$crit_days < 10#$warn_days )) || sgai_usage_error "--critical-days must be lower than --warning-days"
if [[ -n $remote ]]; then
  (( ${#files[@]} == 0 )) || sgai_usage_error "use either --file or --remote, not both"
  [[ $remote =~ ^[A-Za-z0-9]([A-Za-z0-9.-]{0,251}[A-Za-z0-9])?(:[0-9]{1,5})?$ ]] || sgai_usage_error "invalid --remote value (HOST or HOST:PORT): '$remote'"
  [[ $remote == *:* ]] || remote="$remote:443"
  port=${remote##*:}; (( 10#$port >= 1 && 10#$port <= 65535 )) || sgai_usage_error "invalid port in --remote: $port"
  [[ -z $servername || $servername =~ ^[A-Za-z0-9.-]+$ ]] || sgai_usage_error "invalid --servername"
  sgai_require_cmd openssl date timeout
else
  [[ -z $servername ]] || sgai_usage_error "--servername is only valid with --remote"
  (( ${#files[@]} )) || sgai_usage_error "--file CERT (repeatable) or --remote HOST[:PORT] is required"
  sgai_require_cmd openssl date
  for f in "${files[@]}"; do [[ -f $f && -r $f ]] || sgai_die "$SGAI_EXIT_NOINPUT" "certificate file not found or unreadable: $f"; done
fi

now=$(date -u +%s)
results=()
remote_pem=""
inspect() {   # $1 label, $2 PEM/DER file, or "-" for the PEM received with --remote (kept in memory, no temp file)
  local label=$1 cert=$2 out subject issuer nb na nb_s na_s days sev reason
  local fields=(-noout -subject -issuer -startdate -enddate -nameopt RFC2253)
  if [[ $cert == - ]]; then
    out=$(openssl x509 "${fields[@]}" 2>/dev/null <<< "$remote_pem") || sgai_die "$SGAI_EXIT_NOINPUT" "not a readable X.509 certificate: $label"
  else
    out=$(openssl x509 -in "$cert" "${fields[@]}" 2>/dev/null) ||
      out=$(openssl x509 -inform DER -in "$cert" "${fields[@]}" 2>/dev/null) ||
      sgai_die "$SGAI_EXIT_NOINPUT" "not a readable X.509 certificate: $label"
  fi
  subject=$(sed -n 's/^subject=[[:space:]]*//p' <<< "$out"); issuer=$(sed -n 's/^issuer=[[:space:]]*//p' <<< "$out")
  nb=$(sed -n 's/^notBefore=//p' <<< "$out"); na=$(sed -n 's/^notAfter=//p' <<< "$out")
  nb_s=$(date -u -d "$nb" +%s 2>/dev/null) && na_s=$(date -u -d "$na" +%s 2>/dev/null) || sgai_die "$SGAI_EXIT_UNAVAILABLE" "GNU date is required to parse certificate dates"
  days=$(( (na_s - now) / 86400 )); (( na_s < now && (na_s - now) % 86400 != 0 )) && days=$((days - 1))
  if (( na_s <= now )); then sev=CRITICAL reason="expired"
  elif (( nb_s > now )); then sev=CRITICAL reason="not yet valid"
  elif (( days < 10#$crit_days )); then sev=CRITICAL reason="expires in less than $crit_days days"
  elif (( days < 10#$warn_days )); then sev=WARNING reason="expires in less than $warn_days days"
  else sev=OK reason="valid"; fi
  sgai_note_severity "$sev"
  results+=("$label"$'\037'"$subject"$'\037'"$issuer"$'\037'"$(date -u -d "@$nb_s" '+%Y-%m-%dT%H:%M:%SZ')"$'\037'"$(date -u -d "@$na_s" '+%Y-%m-%dT%H:%M:%SZ')"$'\037'"$days"$'\037'"$sev"$'\037'"$reason")
}

if [[ -n $remote ]]; then
  host=${remote%:*}
  remote_pem=$(timeout 10 openssl s_client -connect "$remote" -servername "${servername:-$host}" </dev/null 2>/dev/null |
    openssl x509 -outform PEM 2>/dev/null) || sgai_die "$SGAI_EXIT_NOINPUT" "no certificate received from $remote"
  inspect "$remote" -
else
  for f in "${files[@]}"; do inspect "$f" "$f"; done
fi
status=$SGAI_WORST

if $json; then
  printf '{"tool":"ssl_checker","version":%s,"status":%s,"mode":%s,"thresholds_days":{"warning":%s,"critical":%s},"certificates":[' \
    "$(sgai_json_str "$SGAI_TOOLKIT_VERSION")" "$(sgai_json_str "$(sgai_status_name "$status")")" "$(sgai_json_str "$([[ -n $remote ]] && echo remote || echo local)")" "$((10#$warn_days))" "$((10#$crit_days))"
  sep=""
  for r in "${results[@]}"; do
    IFS=$'\037' read -r label subject issuer nb na days sev reason <<< "$r"
    printf '%s{"source":%s,"subject":%s,"issuer":%s,"not_before":%s,"not_after":%s,"days_left":%s,"severity":%s,"reason":%s}' "$sep" \
      "$(sgai_json_str "$label")" "$(sgai_json_str "$subject")" "$(sgai_json_str "$issuer")" "$(sgai_json_str "$nb")" "$(sgai_json_str "$na")" "$(sgai_json_num "$days")" "$(sgai_json_str "$sev")" "$(sgai_json_str "$reason")"
    sep=","
  done
  printf ']}\n'
else
  printf 'SGAI-LNX01 SSL Checker (%s) - status %s\n' "$([[ -n $remote ]] && echo "remote, explicit" || echo "local files only")" "$(sgai_status_name "$status")"
  for r in "${results[@]}"; do
    IFS=$'\037' read -r label subject issuer nb na days sev reason <<< "$r"
    printf '  [%s] %s\n      subject: %s\n      issuer:  %s\n      valid:   %s .. %s (%s days left; %s)\n' "$sev" "$label" "$subject" "$issuer" "$nb" "$na" "$days" "$reason"
  done
fi
exit "$status"
