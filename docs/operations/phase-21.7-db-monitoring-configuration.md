# Phase 21.7 - PostgreSQL and Monitoring Configuration (audit findings H2 and H3)

**Date:** 2026-11-09 · **Scope:** static configuration review and file fixes for SGAI-DB01 (PostgreSQL) and SGAI-MON01 (Prometheus, Grafana, Loki) · **Nothing was started or deployed.**
Validation record: [../testing/phase-21.7-db-monitoring-validation.md](../testing/phase-21.7-db-monitoring-validation.md) · Findings source: [../project/final-audit-report.md](../project/final-audit-report.md)

This is a learning/portfolio laboratory on one Windows 11 host (Docker Desktop is the only Docker Engine; the 11 server names are logical identities, not 11 machines). Statements below describe configuration that has been reviewed and statically checked, not a running or production-grade system.

## 1. Status labels

| Component | Configuration | Runtime | Deployment gate |
|---|---|---|---|
| SGAI-DB01 (PostgreSQL 16.6-alpine) | `STATICALLY_VALIDATED` | `NOT_RUN` | `BLOCKED_RESOURCE_LIMIT` (and Docker engine stopped); not `DEPLOYED` |
| SGAI-MON01: Prometheus + Grafana (profile `minimal`) | `STATICALLY_VALIDATED` | `NOT_RUN` | `BLOCKED_RESOURCE_LIMIT`; not `DEPLOYED` |
| SGAI-MON01: Loki (profile `logging`) | `DESIGNED` (config never loaded by Loki) | `NOT_RUN` | `BLOCKED_RESOURCE_LIMIT`; not `DEPLOYED` |
| Alertmanager, exporters, Alloy, Grafana UI access path | `DESIGNED` / `PLANNED` only | `NOT_RUN` | not applicable yet |

## 2. PostgreSQL configuration decisions (H2)

### Question and finding
The database Compose file used `cap_drop: ["ALL"]` with the stock image running as root. Does that start?

Evidence (read from the upstream sources, because pulling the image is not allowed in this phase): `docker-library/postgres` `docker-entrypoint.sh` and the `16/alpine` Dockerfile.

| Source fact | Consequence |
|---|---|
| When started as root, `docker_create_db_directories` runs `find "$PGDATA" ! -user postgres -exec chown postgres` and the entrypoint then does `exec gosu postgres ...` | needs CAP_CHOWN (and CAP_FOWNER for chmod), CAP_SETUID and CAP_SETGID. With `cap_drop: ALL` the chown and the privilege step-down cannot succeed -> the container would exit. **The original configuration was expected to fail.** |
| The same function runs those chown/gosu steps **only** `if [ "$user" = '0' ]`; for any other uid it only does `mkdir -p`, `chmod 00700 "$PGDATA" \|\| :` and `chmod 03775 /var/run/postgresql \|\| :` (failures ignored) | a non-root start needs no capability at all |
| Dockerfile: `install --directory --owner postgres --group postgres --mode 1777 "$PGDATA"` with the comment "this 1777 will be replaced by 0700 at runtime (allows semi-arbitrary --user values)"; `/var/run/postgresql` is created `postgres:postgres`, mode `3777`; `postgres` user is **uid/gid 70** in the Alpine variant | the data directory and the socket directory are already writable by uid 70; an empty named volume mounted at `/var/lib/postgresql/data` inherits that directory's ownership and mode on first use |
| `initdb` needs the current uid to exist in `/etc/passwd` (otherwise `nss_wrapper` is used) | uid 70 exists in the image |
| `docker_temp_server_start` starts the init-time server with `-c listen_addresses=''` (unix socket only) | a TCP health probe cannot report "ready" before initialisation has finished |

### Decision (applied in `docker/compose/database/docker-compose.yml`)

| Setting | Value | Reason |
|---|---|---|
| `user` | `"70:70"` | run as the image's own non-root user; makes `cap_drop: ALL` compatible without adding anything back |
| `cap_drop` / `cap_add` | `["ALL"]` / none | no capability is required once root is not used; nothing is re-added "just in case" |
| `security_opt` | `no-new-privileges:true` | unchanged; compatible because nothing needs privilege escalation |
| `restart` | `"no"` (was `unless-stopped`) | Docker Desktop would otherwise start the database at login and compete for RAM; heavy profiles run one at a time |
| `hostname` / network alias | `sgai-db01` | the logical server name resolves on `sgai_db_net`; service `postgres`, container `sgai-db-postgres` are unchanged |
| healthcheck | `pg_isready -h 127.0.0.1 -p 5432 -U $$POSTGRES_USER -d $$POSTGRES_DB` | checks the configured database and user (the `$$` is expanded inside the container); TCP avoids the init-time false positive |
| everything else | unchanged | image `postgres:16.6-alpine`, `internal: true` network, no published port, volume `sgai_db_data`, `PGDATA` in a subdirectory, 0.75 CPU / 1 GiB |

### Not applied (and why)
- **`read_only: true`**: possible in principle, but it would require writable `tmpfs` or volumes for `/var/run/postgresql` and `/tmp` in addition to the data volume, and cannot be proven without starting the container. It stays "evaluated, not asserted" until an approved runtime test exists. Hardening that cannot be verified is not added for appearance.
- **Root start with a minimal capability set** (`CHOWN`, `FOWNER`, `SETUID`, `SETGID`, possibly `DAC_OVERRIDE`): documented only as a **contingency** if the non-root start fails at the first approved run (for example because a volume was created with different ownership). It is not in the file.
- **Tuning** (`shared_buffers` etc. from `architecture/database-performance.md`): still planning values; no `postgresql.conf` or `command` override is applied.
- **`POSTGRES_PASSWORD_FILE` / Docker file secrets**: a stronger mechanism, noted as a future improvement; one mechanism (env from an untracked `.env`) is used consistently for both stacks.

### Security model (what is and is not claimed)
- Not reachable from the host or other networks: no published port, `internal: true` network (also means **no client can connect yet**; a client path is an open design item, audit A3).
- Non-root process, all capabilities dropped, no privilege escalation, memory/CPU limits, no Docker socket, no privileged mode.
- Password: `${POSTGRES_PASSWORD:?...}` - required, no default, no value in the repository; supplied from an untracked `docker/compose/database/.env` (ignored by Git; `.env.example` holds only `SET_ONLY_IN_LOCAL_UNTRACKED_ENV`). Residual risk: environment variables are visible through `docker inspect` to anyone with Docker access.
- Authentication: the entrypoint appends `host all all all <password_encryption>` (scram-sha-256 on PostgreSQL 16) for network connections; `initdb`'s default `trust` for local/loopback connections inside the container is expected but **not verified at runtime**. Roles/least privilege follow `database/security/*` (design only).
- No encryption in transit, no audit logging, no backup (SGAI-BKP01 `NOT_RUN`).

## 3. Monitoring configuration decisions (H3)

### Findings and changes

| Finding | Evidence | Change |
|---|---|---|
| `prometheus.yml` loaded `/etc/prometheus/rules/*.yml` but nothing was mounted there | Compose volumes of the `prometheus` service | mount `monitoring/config/alerts.yml` read-only at `/etc/prometheus/rules/alerts.yml`; the glob now matches a real file |
| Two scrape jobs pointed at `node-exporter:9100` and `postgres-exporter:9187`, services that do not exist | Compose services | removed from the active config; documented as PLANNED in [monitoring/config/planned-scrape-targets.md](../../monitoring/config/planned-scrape-targets.md) |
| No Grafana admin password handling (image default `admin`/`admin`) | Grafana Dockerfile; no env in Compose | `GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_ADMIN_PASSWORD:?...}` (required, no default), admin user default `sgai_admin`, sign-up and anonymous access off, analytics/update checks off |
| Grafana provisioning and dashboards not mounted | no provisioning directory existed | added `monitoring/provisioning/datasources/prometheus.yml` and `.../dashboards/dashboards.yml`; mounts for both and for `monitoring/dashboards` |
| Grafana state would be lost on container recreation | no volume | named volume `sgai_grafana_data` at `/var/lib/grafana` |
| Loki would ignore the project config: the image reads `/etc/loki/local-config.yaml`, the file was mounted at `/etc/loki/config.yml` | Loki 3.4.2 Dockerfile `CMD ["-config.file=/etc/loki/local-config.yaml"]` | `command: ["-config.file=/etc/loki/config.yml"]` |
| Planned 3-day metric retention not enforced (Prometheus default is 15 days) | `architecture/monitoring-resource-plan.md` vs no flag | `command` repeats the image defaults and adds `--storage.tsdb.retention.time=3d --storage.tsdb.retention.size=512MB` |
| No capability drop, no healthchecks | audit S2 | `cap_drop: ALL` + `no-new-privileges` on all three (images run as non-root: Prometheus `nobody`, Grafana uid 472, Loki uid 10001); healthchecks for Prometheus (`wget .../-/healthy`) and Grafana (`curl .../api/health`; `curl` is installed in the image); none for Loki (tool availability not confirmed) |
| Alert summaries claimed "planned target" | `alerts.yml` | summaries now say what is true; `DiskUsageCritical` is documented as inert until a node exporter exists |

### Scrape scope (active targets)
`prometheus` -> `localhost:9090` and `grafana` -> `grafana:3000` only: both are Compose services of profile `minimal`, on `sgai_mon_net`. Loki, node exporter, PostgreSQL exporter, cAdvisor, Nginx, AI demo and Alertmanager are **PLANNED** (table in `planned-scrape-targets.md`). There is no `alerting:` block and no Alertmanager service, so no alert is sent anywhere; alerts would be visible only in the Prometheus UI.

### Grafana secret management
- Source: `docker/compose/monitoring/.env` (untracked, ignored by `docker/**/.env`). `.env.example` shows only the names and the placeholder `SET_ONLY_IN_LOCAL_UNTRACKED_ENV`.
- `docker compose config` fails with "required variable GRAFANA_ADMIN_PASSWORD" when the variable is missing, so Grafana cannot start with a default password.
- Grafana applies the admin password only when its database is created (first start of the volume); rotating it later is done in Grafana (`grafana cli admin reset-admin-password` or the UI), not by editing `.env`.
- Not used: file-based secrets (`..._FILE`), a secret store. Residual risk as for PostgreSQL (visible via `docker inspect`).

### Provisioning
- Datasource `Prometheus` (`uid: sgai-prometheus`, `http://prometheus:9090`, no credentials). A Loki datasource is PLANNED.
- Dashboard provider reads `/var/lib/grafana/dashboards` (mount of `monitoring/dashboards`). The six dashboards are **placeholders** (a title and a text panel); they show no data and are labelled `(PLANNED)`.

### Architecture notes
- Network `sgai_mon_net` is `internal: true`: **Grafana and Prometheus are not reachable from the host** and no port is published. A UI access path (for example a second, non-internal network with a loopback-only publication for Grafana) is a design decision that needs its own approval; it is not implemented.
- `sgai_db_net` and `sgai_mon_net` are separate and both internal, so a future PostgreSQL exporter needs a deliberately shared network.
- Names: service `prometheus`/`grafana`/`loki`, volumes `sgai_prometheus_data`, `sgai_grafana_data`, `sgai_loki_data`, network `sgai_mon_net`, project `sgai-monitoring-lab` (as documented elsewhere).

## 4. Resource requirements (limits as configured; not measured)

| Stack | Limits | Disk | Note |
|---|---|---|---|
| PostgreSQL | 0.75 CPU, 1 GiB (registry recommends 1.5 GiB) | volume `sgai_db_data`, size not capped | |
| Monitoring `minimal` | Prometheus 0.25 CPU / 512 MiB + Grafana 0.25 CPU / 384 MiB = 896 MiB | Prometheus capped at 512 MB retention size; Grafana volume small | |
| Monitoring `logging` | + Loki 0.25 CPU / 512 MiB | retention intent 24 h, **not enforced** (see section 6); Phase 21.17: compactor retention configured, static only | |
| Docker Desktop VM | not measured | | |

Last measured available RAM: 768 MiB on 2026-11-09 (earlier 460 MiB). No new measurement was taken in this phase and it must not be assumed current; deployment stays `BLOCKED_RESOURCE_LIMIT` until a fresh check shows headroom. Per the resource policy, the database and monitoring profiles do not run together with AI workloads.

## 5. Deployment prerequisites (all unmet)

1. Fresh read-only resource check and explicit approval; Docker Desktop engine started by the user.
2. Local untracked `.env` files with real values chosen by the user (never committed): `POSTGRES_PASSWORD`; `GRAFANA_ADMIN_PASSWORD`.
3. Approval for image pulls (`postgres:16.6-alpine`, `prom/prometheus:v3.2.1`, `grafana/grafana:11.5.2`, `grafana/loki:3.4.2`), named networks and volumes.
4. Database: backup/restore plan before persistent data (SGAI-BKP01 `NOT_RUN`); a client path and role/schema decisions; first-start verification of the non-root configuration (contingency above).
5. Monitoring: decide the UI access path; start Prometheus and Grafana only (profile `minimal`); verify config with `promtool` and the healthchecks; Loki only after `loki -verify-config`.
6. Rollback: `docker compose ... stop`; removal with `down` **without** `-v` only on approval; deleting `sgai_db_data`, `sgai_prometheus_data`, `sgai_grafana_data` or `sgai_loki_data` is a separate approval. Never prune.

## 6. Known limitations and what was NOT verified at runtime

- No container was started: whether PostgreSQL starts as uid 70 under `cap_drop: ALL` on a fresh named volume, whether the three healthchecks work (BusyBox `wget` in the Prometheus image, `curl` in Grafana, `pg_isready` in the Postgres image), whether Prometheus accepts the config and rule file, and whether Grafana loads the provisioning and shows the dashboards are all `NOT_RUN`.
- Evidence limits: the PostgreSQL entrypoint/Dockerfile were read from `docker-library/postgres` `master` (Alpine 3.23 variant), not from the exact `16.6-alpine` image; the relevant lines (uid 70, 1777 data directory, root-only chown/gosu) have been stable for years but this is an assumption until run. Prometheus 3.2.1, Grafana 11.5.2 and Loki 3.4.2 Dockerfiles were read at their tags.
- Static checks cannot replace `promtool check config/rules`, `loki -verify-config`, `pg_isready`, or a Grafana provisioning load; none of those tools was run.
- Loki: `limits_config.retention_period: 24h` has no effect without compactor retention (`retention_enabled`, `delete_request_store`); no `common.storage` filesystem block is set; not changed because it cannot be verified here. **Phase 21.17 update (static only):** `monitoring/config/loki.yml` now sets `common.storage.filesystem` (`/loki/chunks`, `/loki/rules`) and a `compactor` block (`working_directory: /loki/compactor`, `retention_enabled: true`, `delete_request_store: filesystem`); keys checked against the Loki v3.4.2 source. `loki -verify-config` and actual deletion are still `NOT_RUN`.
- `DiskUsageCritical` is inert; there is no Alertmanager and no alert delivery; the six dashboards show nothing.
- PostgreSQL tuning values, `read_only`, TLS, audit logging, backup and monitoring of the database are not implemented.
- Images are pinned by tag, not by digest; no vulnerability scan.
- The `internal: true` networks mean nothing is reachable until an access design is approved.
