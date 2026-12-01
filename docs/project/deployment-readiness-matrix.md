# Deployment Readiness Matrix

**Date:** 2026-11-09 · **Basis:** repository files plus read-only measurements taken during the final audit. **Nothing was deployed.** This matrix assesses readiness for *human review*; it does not authorise any action.
Related: [final-audit-report.md](final-audit-report.md) (finding IDs C/H/A/S/D), [../testing/final-audit-validation.md](../testing/final-audit-validation.md).

Allowed statuses: `READY_FOR_REVIEW`, `BLOCKED_RESOURCE_LIMIT`, `BLOCKED_DEPENDENCY`, `NOT_READY`, `NOT_APPLICABLE`. `READY_FOR_REVIEW` means "a reviewer can decide", not "safe to start": every service below still needs explicit approval.

## Environment at assessment time

| Item | Value |
|---|---|
| RAM available | **768 MiB** of 16,074 MiB (project `resource-monitor.py`; earlier snapshot was 460 MiB - it varies with open applications) |
| Disk free | 147,105 MiB (C:) |
| Docker | client 28.3.2, **engine not running**; WSL distros `Ubuntu`, `Ubuntu-24.04`, `docker-desktop` all `Stopped` |
| Host edition | Windows 11 Home (Hyper-V host role not offered on Home; not tested here) |
| Ports | 8088, 8080, 5432, 9090, 3000, 3100, 5000, 8000 not listening |
| Missing tools | nginx, psql, restic, borg, ansible, k3s, helm, kind, mlflow, VirtualBox/VMware |
| Re-measurement 2026-11-16 19:50 (+03:00, Phase 21.13) | RAM available **2,640 MiB**, disk free 138,013 MiB, engine still **not running**, WSL distros `Stopped`, no listener on 8088/8080/5432/9090/3000/3100. The values above are the 2026-11-09 assessment; per-service statuses below were **not** re-evaluated, except the SGAI-WEB01 gate (`BLOCKED_DEPENDENCY`, see `docs/testing/phase-21.13-post-commit-resource-deployment-gate.md`) |

## Summary

| Service | Status | Main reason |
|---|---|---|
| SGAI-WEB01 | `READY_FOR_REVIEW` | smallest footprint; H1 (healthcheck Host) fixed statically and C1 (ignored files) fixed and committed in Phase 21.5; real Nginx behaviour still unverified |
| SGAI-DB01 | `BLOCKED_RESOURCE_LIMIT` | 1 GiB limit vs 768 MiB available; design defects H2 |
| SGAI-MON01 | `BLOCKED_RESOURCE_LIMIT` | ~896 MiB limits vs 768 MiB available; design gaps H3 |
| SGAI-BKP01 | `BLOCKED_DEPENDENCY` | no tool installed, no target, nothing to back up yet; address `10.30.80.10` assigned (PLANNED; not checked on any real network) and Restic is the primary *candidate*, not selected or installed (ADR-P21-001/002, 2026-11-16; ADR-P21-010 flow direction and ADR-P21-011 planning prerequisites approved 2026-12-01: no cross-zone rule on one laptop, external drive as target, password manager plus offline copy for the key; the drive is not available yet and nothing is installed) |
| SGAI-AI01 | `READY_FOR_REVIEW` (local, no Docker) | small demo; port bind needs approval |
| SGAI-MLO01 | `NOT_READY` | no configuration exists; MLflow absent |
| SGAI-DC01 | `BLOCKED_RESOURCE_LIMIT` | 3-4 GB VM; no VM host on Windows Home (also dependency-blocked) |
| SGAI-K8S01 | `BLOCKED_RESOURCE_LIMIT` | 2-4 GB (8 GiB in one file); no cluster tool chosen |

## Per-service detail

### SGAI-WEB01 - Nginx + portal: `READY_FOR_REVIEW`

> Phase 21.5 update: H1 and C1 below are remediated (see `docs/testing/phase-21.5-remediation-validation.md`). H1 is verified statically only; C1 takes effect when the staged files are committed. Remaining preconditions are items 3-5.

| Aspect | Assessment |
|---|---|
| Requirements | Docker Desktop engine running; pull `nginx:1.27.5-alpine`; create `sgai_web_net` (bridge); container `sgai-web-nginx`; read-only bind mounts of `web/nginx/{nginx.conf,conf.d,snippets,html}` |
| Resources | limit 0.25 CPU / 128 MiB (inventory says 256 MB; plan 128-256). Docker Desktop VM overhead **not measured** |
| Ports | `127.0.0.1:8088 -> 8080` only; currently free |
| Dependencies | none at runtime (static content) |
| Security risks | loopback only, read-only FS, `cap_drop ALL`, `no-new-privileges`: good. Open: real header delivery unverified (S1); no TLS (acceptable on loopback); bind mount serves the live working tree including uncommitted edits; unknown `Host` returns 444 **by design** (documented in `web/nginx/README.md`; H1 resolved by sending the right Host in the healthcheck) |
| Rollback | recorded: `docker compose -f docker/compose/web/docker-compose.yml stop nginx` (leaves container and network). ~~Full removal would be `down` without `-v`, which is not recorded~~ Phase 21.17: full procedure recorded in `docs/operations/phase-21-rollback-guide.md` (logs saved outside the repository, `stop nginx`, port checks, `down` without `-v` only with separate approval, image kept, removal and post-rollback checks, Git revert only after review); written only, never run. Phase 21.20: registry entry and the nine steps are guarded by the static test `tests/phase_21/test_web01_rollback_config.py` (consistency only, not a rollback run) |
| Missing validation | `nginx -t`; real `Content-Security-Policy`/`X-Frame-Options` headers; **the new healthcheck against a real container (BusyBox `wget --header` in the pinned image is expected, not run)**; `/healthz`; 405 for non-GET; 444 for unknown Host; log output |
| Preconditions | 1) ~~fix H1~~ **done (healthcheck sends `Host: health.ad.serumayged.test`; static only)**; 2) ~~fix C1~~ **done in the working tree/index; commit still pending, needed if deploying from a clone**; 3) fresh RAM/port/Docker inventory immediately before; 4) explicit approval for pull, network, container and port; 5) document how the portal is reached (Host header or name mapping - a hosts/DNS change is outside this repo's approvals) |

### SGAI-DB01 - PostgreSQL: `BLOCKED_RESOURCE_LIMIT`

> Phase 21.7 update: H2 remediated **statically** (configuration `STATICALLY_VALIDATED`, runtime `NOT_RUN`, not `DEPLOYED`). The Compose file now runs as uid 70 with `cap_drop: ALL` and no added capabilities, has a TCP `pg_isready` healthcheck, `restart: "no"` and alias `sgai-db01`. The resource block is unchanged. Details: `docs/operations/phase-21.7-db-monitoring-configuration.md`.

| Aspect | Assessment |
|---|---|
| Requirements | engine running; pull `postgres:16.6-alpine`; network `sgai_db_net` (`internal: true`); volume `sgai_db_data`; local untracked `.env` with `POSTGRES_PASSWORD` |
| Resources | limit 0.75 CPU / 1 GiB (recommended 1.5 GiB) - exceeds the 768 MiB available |
| Ports | none published (5432 only inside the project network) |
| Dependencies | backup plan before persistent data (SGAI-BKP01 `NOT_RUN`); a client path (none: A3); password handling |
| Security risks | ~~`restart: unless-stopped`~~ now `"no"`; no TLS; credentials only via local env (required, no default; visible via `docker inspect`); ~~`cap_drop ALL` with root start~~ now non-root `70:70` (H2, static only; non-root first start unverified) |
| Rollback | recorded: `stop`. Volume persists; deleting `sgai_db_data` needs separate approval; never `-v` or prune |
| Missing validation | container start as uid 70 on a fresh volume, `pg_isready` over TCP, init, roles/schema, tuning (not applied), backup/restore |
| Preconditions | RAM headroom; ~~resolve H2~~ (done statically) and A3 (client path); define backup/restore first; create `.env` locally; approval for image, network, volume, container |

### SGAI-MON01 - Prometheus / Grafana / Loki: `BLOCKED_RESOURCE_LIMIT`

> Phase 21.7 update: H3 remediated **statically** (configuration `STATICALLY_VALIDATED` for Prometheus + Grafana, Loki `DESIGNED`; runtime `NOT_RUN`; not `DEPLOYED`). Rules mounted, placeholder scrape targets moved to a PLANNED list, Grafana password required from an untracked `.env`, provisioning mounted, Loki config path and 3-day retention fixed. Still no UI access path (internal network) and no Alertmanager. Details: `docs/operations/phase-21.7-db-monitoring-configuration.md`.

| Aspect | Assessment |
|---|---|
| Requirements | engine; images `prom/prometheus:v3.2.1`, `grafana/grafana:11.5.2` (profile `minimal`), `grafana/loki:3.4.2` (profile `logging`); network `sgai_mon_net` (internal); volumes for Prometheus, Grafana and Loki |
| Resources | limits 512 + 384 MiB (minimal) = 896 MiB, +512 MiB for Loki; available 768 MiB |
| Ports | none published, so the Grafana UI is unreachable until a loopback port is approved |
| Dependencies | exporters (node, cAdvisor, Postgres) do not exist (PLANNED targets, not scraped); DB network not shared; ~~rule files not mounted~~ mounted (H3) |
| Security risks | ~~default credentials~~ password required from env; ~~no healthchecks / `cap_drop`~~ added for Prometheus and Grafana / all three (S2, static); ~~Loki retention not enforced~~ Loki compactor retention (24h, `delete_request_store: filesystem`) configured in Phase 21.17, static only, `loki -verify-config` not run; Grafana password visible via `docker inspect` |
| Rollback | not recorded in the service registry (only web/db/ml demo are); would be `stop`, volumes kept |
| Missing validation | `promtool check config/rules`, `loki -verify-config`, Grafana provisioning load (6 placeholder dashboards never loaded), healthchecks, alert routing (no Alertmanager) |
| Preconditions | RAM headroom (stop other workloads first); ~~complete H3~~ (done statically); decide UI access path; registry entry with rollback; approvals for images/network/volumes/port |

### SGAI-BKP01 - backup and restore: `BLOCKED_DEPENDENCY`

| Aspect | Assessment |
|---|---|
| Requirements | a backup tool (Restic primary candidate; Borg and PBS are evaluated alternatives only - ADR-P21-002) - none installed; an encrypted repository location outside Git; key/secret storage (`NOT_DEFINED`); RPO/RTO (`NOT_DEFINED`) |
| Resources | planned 1-2 vCPU, 1-2 GB + storage |
| Ports | PBS-only port 8007 was removed from the default FW-004 rule (ADR-P21-002); Restic needs 22/443 depending on the backend |
| Dependencies | data to protect (SGAI-DB01 not deployed); isolated restore target; IP `10.30.80.10` assigned (PLANNED; real-network collision check still required); tool: Restic primary candidate, not installed |
| Security risks | key management, backup access separate from admin, restore into production by mistake |
| Rollback | n/a until a repository exists; first test must use a throw-away repository |
| Missing validation | any backup, integrity check or restore |
| Preconditions | decide tool and target; resolve A1/A2; deploy something worth backing up; install tool (approval); define restore test |

### SGAI-AI01 - model inference: `READY_FOR_REVIEW` (local, non-Docker)

| Aspect | Assessment |
|---|---|
| Requirements | Python 3.12 with scikit-learn, FastAPI, Uvicorn, Joblib (all present); `train.py` regenerates the artifact (ignored by Git) |
| Resources | registry: 256 MiB required / 512 MiB recommended, 1 CPU; fits in 768 MiB if little else is open; GPU not used (`NOT_DEFINED`) |
| Ports | none registered; a Uvicorn bind (loopback) would need an approved port |
| Dependencies | none; no Dockerfile or `model-serving/` content exists, so no containerised path |
| Security risks | `/predict` unauthenticated; `joblib.load` on every request (S4); synthetic data only |
| Rollback | stop the process; delete only `ai/phase-21-demo/artifacts/` after review |
| Missing validation | real HTTP calls, input fuzzing, load, concurrent loads of the artifact |
| Preconditions | approval for a loopback port; keep loopback; load the model once and verify the artifact hash if it is ever served beyond the demo |

### SGAI-MLO01 - MLflow / MLOps: `NOT_READY`

| Aspect | Assessment |
|---|---|
| Requirements | MLflow server + backend store; `mlops/` contains only `.gitkeep` - no Compose, config or resource profile; `mlflow` is not installed |
| Resources | plan 512 MiB-1 GiB |
| Ports | none allocated (MLflow default 5000 would need allocation) |
| Dependencies | PostgreSQL (SGAI-DB01, blocked) or a filesystem artifact store; artifacts must stay outside Git |
| Security risks | MLflow has no authentication by default |
| Rollback | n/a |
| Missing validation | everything |
| Preconditions | write the Compose/profile and registry entry, choose backend, then review |

### SGAI-DC01 - IAM / AD / DNS: `BLOCKED_RESOURCE_LIMIT` (also dependency-blocked)

| Aspect | Assessment |
|---|---|
| Requirements | a VM running Windows Server (evaluation licence) or Samba AD on Linux; a hypervisor; virtual network; DNS design `ad.serumayged.test` at `10.30.20.10` |
| Resources | 2 vCPU, 3-4 GB - far above 768 MiB available |
| Ports | AD/DNS (53, 88, 389, 445, ...) inside an isolated virtual network only |
| Dependencies | no hypervisor decided or installed; host is Windows 11 Home (A9); SGAI-NET01 / isolated network |
| Security risks | one DC = no HA; domain-admin separation; no public exposure |
| Rollback | VM snapshot / delete VM (no VM exists) |
| Missing validation | all AD/LDAP/Kerberos/GPO behaviour |
| Preconditions | decide hypervisor and AD flavour; free 4 GB+ RAM; approvals for installation and VM creation |

### SGAI-K8S01 - Kubernetes lab: `BLOCKED_RESOURCE_LIMIT`

| Aspect | Assessment |
|---|---|
| Requirements | a cluster tool (k3s/kind/k3d/Minikube undecided; none installed; Docker Desktop's `kubectl` is present but cluster state unknown); a CNI that enforces NetworkPolicy |
| Resources | 2 vCPU / 2-4 GiB planning profile in all documents (ADR-P21-003; `logical-vms.yaml` aligned); plan only, no claim that the host can run a cluster; available 768 MiB at the last measurement |
| Ports | API server and node ports not planned |
| Dependencies | Docker or WSL running; must not run beside DB/monitoring/AI profiles (resource policy) |
| Security risks | quotas and default-deny policies are examples only; never applied |
| Rollback | destroy the cluster (none exists) |
| Missing validation | manifests never parsed by `kubectl`; no cluster behaviour |
| Preconditions | pick one tool and one resource figure; free RAM; approval for install and cluster creation |

## Other logical identities (for completeness)

| Identity | Status | Note |
|---|---|---|
| SGAI-LNX01 | `NOT_APPLICABLE` | WSL2 lab host identity; tools `LAB_VALIDATED` earlier; not a deployable service |
| SGAI-NET01 | `BLOCKED_DEPENDENCY` | OPNsense VM needs a hypervisor and two virtual NICs |
| SGAI-CLD01 | `NOT_APPLICABLE` | optional; only if a free offer is verified; no account exists |
| SGAI-SEC01, SGAI-AUTO01 | `NOT_APPLICABLE` | logical documentation/control identities, not servers (inventory ambiguity A6) |

## Sequencing recommendation

1. SGAI-WEB01 alone (after H1/C1) with a fresh resource check; stop it before anything else.
2. Re-measure RAM. Only if headroom exists: SGAI-AI01 loopback demo (no Docker) - or SGAI-DB01 after H2/A3, never together with monitoring (resource policy: heavy profiles are sequential).
3. SGAI-MON01 after the database and with exporters designed; SGAI-BKP01 after there is data and a chosen tool.
4. VM-based and Kubernetes services only after a hypervisor/cluster decision and a larger memory budget.

## Local infrastructure deployment readiness checklist (global)

This is the checklist for starting **any** service on this laptop. It is separate from the public-repository release checklist (`docs/project/public-repository-readiness.md`); passing one says nothing about the other. Status today: **nothing below has been applied** and no service is `DEPLOYED`.

| # | Requirement | Status | Notes |
|---|---|---|---|
| 1 | Fresh read-only RAM and disk measurement immediately before the step | PENDING | last values (768 MiB RAM available, 147,105 MiB disk free) date from 2026-11-09 and must not be reused |
| 2 | Docker Desktop started by the owner (the repository never starts it) | PENDING | engine was not running at the last check |
| 3 | One service at a time (heavy profiles are sequential; first candidate SGAI-WEB01) | PENDING | order in "Sequencing recommendation" |
| 4 | Explicit owner approval per service and per action (image pull, network, volume, container, published port) | PENDING | no approval has been given |
| 5 | Local `.env` files and secrets outside Git (`POSTGRES_PASSWORD`, `GRAFANA_ADMIN_PASSWORD`; no secret in Compose or docs) | PENDING | only `.env.example` placeholders exist; real `.env` files are ignored by Git |
| 6 | Backup and restore plan before any persistent data (database) | PENDING | flow direction and Restic planning prerequisites approved 2026-12-01 (ADR-P21-010, ADR-P21-011); Restic not installed on the host, external drive not available, no restore outside the Phase 21.28 lab drill |
| 7 | Rollback plan: `stop` first; `down` without `-v` only on approval; volumes never deleted or pruned without separate approval | PENDING | recorded per service above; registry covers web, database and the ML demo only; the SGAI-WEB01 record is statically tested since Phase 21.20 (`tests/phase_21/test_web01_rollback_config.py`), never executed |
| 8 | Runtime healthcheck verified (WEB01 Host header, `pg_isready` over TCP, Prometheus/Grafana endpoints) | NOT_RUN | healthchecks exist only as static configuration |
| 9 | Existing non-SERUMAYGED resources (Supabase/fitlog) left untouched; no prune | PENDING | applies to every step |
| 10 | Real-network checks the plan depends on (collision check for `10.30.80.10`, any hosts/DNS mapping, firewall) | NOT_APPLICABLE until a real network, VM host or name mapping is approved | nothing in the repository claims these addresses are free |
