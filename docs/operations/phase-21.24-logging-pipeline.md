# Faz 21.24 - SGAI-MON01 log pipeline (Alloy -> Loki <- Grafana)

**Date:** 2026-11-18 · **Section A (static):** `STATICALLY_VALIDATED`, committed as Phase 21.24a. **Section B (runtime):** see the Phase 21.24 runtime report, if present.

> Limits: no image was pulled, no container started and no Docker command other than `docker compose ... config --quiet` was run in Section A. Nothing here is `DEPLOYED`. ADR-P21-012 is `NEEDS_USER_APPROVAL`.

## 1. Alloy version and sources

| Item | Value | Source (read in this phase) |
|---|---|---|
| Latest stable release | `v1.22.0`, published 2026-11-13, `prerelease: false` | `https://api.github.com/repos/grafana/alloy/releases/latest` |
| Image tag | `grafana/alloy:v1.22.0`, linux/amd64 present, `tag_status: active` | `https://hub.docker.com/v2/repositories/grafana/alloy/tags/v1.22.0` |
| Entrypoint and default command | `ENTRYPOINT ["/bin/alloy"]`, `CMD ["run", "/etc/alloy/config.alloy", "--storage.path=/var/lib/alloy/data"]` | `https://raw.githubusercontent.com/grafana/alloy/v1.22.0/Dockerfile` |
| User | `ARG UID="473"`, `ARG USERNAME="alloy"`; no `USER` instruction in the image | same Dockerfile |
| Data directories | `/var/lib/alloy/data`, `/var/lib/alloy/supervisor` owned by `alloy` | same Dockerfile |
| Logging block | `write_to` tees logs to `loki.*` receivers; `level` `info`; `format` `logfmt` | `https://grafana.com/docs/alloy/latest/reference/config-blocks/logging/` |
| `loki.write` | `endpoint { url = ... }`, `external_labels` (map(string)), exported `receiver` | `https://grafana.com/docs/alloy/latest/reference/components/loki/loki.write/` |

The Dockerfile's comment says that non-root support is "experimental, undocumented"; the compose file sets `user: "473:473"` anyway, and that choice is **not runtime-verified**.

## 2. Access design

See section 15 of `architecture/architecture-decisions/architecture-decision-register.md` (status `NEEDS_USER_APPROVAL`). In short: Loki and Alloy have no host ports; Grafana publishes `127.0.0.1:3000:3000` only and joins `sgai_mon_edge` (not internal) as well as `sgai_mon_net`.

## 3. Changes (static)

| File | Change |
|---|---|
| `monitoring/config/alloy/config.alloy` | new: `logging` block and `loki.write "sgai_loki"` with the push URL and labels `job="sgai_alloy"`, `host="SGAI-MON01"` |
| `monitoring/provisioning/datasources/loki.yml` | new: Loki datasource, `uid: sgai-loki`, `url: http://loki:3100`, not default |
| `docker/compose/monitoring/docker-compose.yml` | grafana: profiles `minimal, logging`, networks add `sgai_mon_edge`, `127.0.0.1:3000:3000`, `depends_on` loki `required: false`; loki: healthcheck (`wget` on `127.0.0.1:3100/ready`, `start_period` 240s); new `alloy` service (`grafana/alloy:v1.22.0`, profile `logging`, uid 473, `cap_drop` ALL, 256 MiB, config mount `:ro`, named volume `sgai_alloy_data`); `sgai_mon_edge` network (not internal); `sgai_alloy_data` volume |
| `operations/phase-21/service-registry.json` | new entry `sgai-monitoring-logging` (SGAI-MON01, `approval_required: true`, port 3000 on loopback) |
| `monitoring/tools/validate_monitoring.py` | compose security rule now allows exactly one published port: `127.0.0.1:3000:3000` |
| `tests/phase_21/test_db_monitoring_config.py` (Phase 21.7) | network/port assertions updated for the Grafana edge exception; datasource check reads all files; `alloy` added to the service set |
| `tests/phase_21/test_operational.py` | expected registry id set includes `sgai-monitoring-logging` |
| `tests/phase_21/test_logging_pipeline_config.py` | new static test (positive checks, 36 negative cases) |
| `architecture/architecture-decisions/architecture-decision-register.md` (section 15) | new ADR-P21-012, `NEEDS_USER_APPROVAL` |

Unchanged on purpose: `monitoring/config/loki.yml`, `sgai_loki_data`, `sgai_mon_net` (`internal: true`), the Phase 21.18 and 21.20 tests.

## 4. Future file source (documented, not enabled)

For the SGAI-WEB01 Nginx access and error logs a file source can be added later, with a host-side or volume-side log path and a reviewed mount. It is **not** in the Phase 21.24 configuration: `local.file_match` and `loki.source.file` appear only in comments. Adding it needs a separate approval, because it mounts log data.

## 5. Healthcheck and the 3-minute readiness observed in Phase 21.23

- Phase 21.23 logs: `auto-joining cluster after timeout` at 16:34:34 UTC; the first `/ready` 200 was seen at about 16:37:33 UTC (about three minutes).
- The exact timeout that delayed the ring join was **not** identified in the configuration or logs. The cause is therefore recorded as `UNKNOWN`; the 240-second `start_period` was chosen from the observation, not from a documented value.

## 6. Verification state

| Check | State |
|---|---|
| Alloy tag exists and is stable | VERIFIED (API and Docker Hub read) |
| `docker compose ... config --quiet` (logging and minimal profiles) | VERIFIED for Compose syntax only |
| Static tests (`test_logging_pipeline_config.py`, updated Phase 21.7/operational/validator tests) | STATICALLY_VALIDATED |
| Alloy configuration validity (`alloy fmt`, `run`) | NOT_RUN |
| Alloy ships logs; Grafana datasource works; ports reachable | NOT_RUN (Section B) |

## Rollback

Status: procedure **written only**. Run in Windows PowerShell from the repository root, one command at a time, only after the owner approves a deployment of this pipeline.

1. Save logs outside the repository: `docker compose -f docker/compose/monitoring/docker-compose.yml --profile logging logs --no-color --timestamps grafana alloy loki` into `%USERPROFILE%\sgai-rollback-logs\sgai-mon01-<yyyyMMdd-HHmm>.log`.
2. Stop in this order: `docker compose -f docker/compose/monitoring/docker-compose.yml stop grafana alloy loki`.
3. Check that `127.0.0.1:3000` is no longer listening; the protected ports `54321`, `54322`, `54323`, `54324` and `54327` must be unchanged.
4. Remove containers only, never volumes: `docker compose -f docker/compose/monitoring/docker-compose.yml rm -f grafana alloy loki`. **Never `-v`, never `down -v`, never `volume prune`, `system prune`, or `network prune`.**
5. Volumes `sgai_loki_data`, `sgai_alloy_data` and `sgai_grafana_data` are kept. Deleting one is a separate approval.
6. Networks `sgai_mon_net` and `sgai_mon_edge` and the images are kept unless separately approved.
7. Post-rollback: `docker ps -a` shows no `sgai-monitoring-lab-*` containers; the log file is present and not empty; Supabase/fitlog containers, ports and volumes are unchanged.
8. Configuration rollback is a Git revert of the reviewed commit, and only with the owner's approval.
