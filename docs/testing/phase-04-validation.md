# Phase 04 Validation — SGAI-WEB01

## Scope and safety result

Phase 04 created static design files only. No Nginx package/service/container/image was installed, built, pulled, started, stopped or restarted. No Docker, WSL, Windows, DNS, firewall, TLS certificate/key, network or port setting was changed. The Compose file was parsed only with `docker compose config --quiet`.

## Tests

| Check | Result |
|---|---|
| Required Nginx files/includes/server blocks | Pass |
| Default Host rejection and duplicate web server name | Pass |
| Security headers, method policy, TLS 1.2/1.3 and no HSTS | Pass |
| Placeholder backend / PostgreSQL non-exposure | Pass |
| Compose project, dedicated network, localhost bind, version pin, resource/security fields | Pass |
| Known Phase 02 Supabase port collision check | Pass (static values only) |
| `docker compose config --quiet` | Pass; no deployment |
| Python syntax / static tests | Pass |
| Bash syntax and passive JSON report | Pass |
| PowerShell AST syntax | Pass |
| Forbidden mutation command scan | Pass after a pattern false-positive was narrowed to actual commands |
| Secrets scan / documentation structure | Pass |

`nginx -t` was not run because no Nginx binary was installed or required. The wrapper reports that condition honestly and only runs the command when explicitly requested in a future phase.

## Deliverables

- `architecture/web-server-architecture.md`, `reverse-proxy-design.md`, `tls-certificate-management.md`, `web-security-hardening.md`, `web-logging-monitoring.md`
- `web/nginx/` static configuration, snippets and demonstration HTML
- `docker/compose/web/docker-compose.yml` and secret-free `.env.example`
- `web/tools/web-check.sh` and `web-check.ps1`
- 11 Turkish web-server training documents and `tests/phase-04/test_web_static.py`

Modified: root `README.md` only.

## Assumptions and limitations

`web.ad.serumayged.test`, `app.ad.serumayged.test`, `api.ad.serumayged.test` and `health.ad.serumayged.test` are planned internal names only; no DNS record exists. Port `127.0.0.1:8088` is a future design choice and was checked only against known Phase 02 documented ports, not reserved. No backend is declared as existing: app/API blocks deliberately return 503. Certificates, rate limits, upstream addresses, authentication, monitoring exporters, firewall rules and log retention require future review and approval.
