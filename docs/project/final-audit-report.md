# Final Repository Audit Report

**Date:** 2026-11-09 (Europe/Istanbul) · **Scope:** read-only audit and documentation · **Auditor:** Claude (session "Faz 21.4 – final repository audit & deployment readiness")
**Companion documents:** [deployment-readiness-matrix.md](deployment-readiness-matrix.md), [../testing/final-audit-validation.md](../testing/final-audit-validation.md), [master-execution-tracker.md](master-execution-tracker.md)

> Boundaries kept: no Docker image pull / container / network / volume, no Nginx or PostgreSQL start, no port opened, no package installed, no Windows / WSL / firewall / DNS change, no commit / reset / clean / stash, no Supabase/fitlog contact, no source file edited. All executable checks ran in an isolated copy of the working tree under the session scratch directory. The only repository changes are the four report files requested.

## Remediation update (Phase 21.5, 2026-11-09)

| Finding | Status | Evidence |
|---|---|---|
| **C1** ignored required files | **FIXED and committed (`a3e28ff`; a real clone of the final commit passed 15-16 test files).** `.gitignore` now uses a narrow allow-list instead of `data/`; the four required files are staged (plain `git add`, no `-f`); regression test `test_repo_integrity.py` added. Clean-clone simulation of the would-be commit: 21/21 PASS (including `final_validation`, `test_frontend`, `test_operational`). A clone of the existing commit `278d1e3` still fails until the commit is made. | [phase-21.5-remediation-validation.md](../testing/phase-21.5-remediation-validation.md) |
| **H1** web healthcheck Host | **FIXED statically; not run on a real Nginx.** The healthcheck now sends `Host: health.ad.serumayged.test`; `default_server` still returns 444; regression test `test_nginx_healthcheck.py` added; `docker compose config --quiet` PASS. | same |
| **H2** database `cap_drop ALL` | **FIXED statically (Phase 21.7; not run).** Evidence from the upstream entrypoint/Dockerfile: root + `cap_drop ALL` cannot chown/`gosu`; non-root `70:70` needs no capability. No capability re-added. | [../operations/phase-21.7-db-monitoring-configuration.md](../operations/phase-21.7-db-monitoring-configuration.md), [../testing/phase-21.7-db-monitoring-validation.md](../testing/phase-21.7-db-monitoring-validation.md) |
| **H3** monitoring Compose | **FIXED statically (Phase 21.7; not run).** Rules mounted, placeholder targets removed (PLANNED list), Grafana password required from untracked `.env`, provisioning mounted, Loki command and retention fixed. | same |
| H4, A1-A10, D1-D8 | unchanged | - |

The sections below are the original audit text (2026-11-09, before remediation); where they describe C1 or H1 as open, read the table above.

## 1. General project status

| Question | Answer |
|---|---|
| Is anything deployed? | **No.** Zero services run. No phase is `DEPLOYED`. |
| What exists | A design/portfolio repository: 471 tracked files (194 in `docs/`, 100 in `architecture/`), Phase 00-20 designs, offline validators, a synthetic scikit-learn demo, and a static operations portal. |
| Repository integrity | *Original audit:* not clean - a fresh clone of the only commit failed 3 tests because `.gitignore` excluded files the tests need (C1). *After Phase 21.5:* C1 fixed in the working tree and index (uncommitted); clean-clone simulation 21/21 PASS. |
| Tests | 19 Python test/validator runs, 5 static sweeps (Python, Bash, PowerShell, YAML, JSON) and 3 Compose config validations on the working tree: all PASS, plus the secret scan. 3 of the same tests FAIL on a clean clone. |
| Deployment | First candidate: **SGAI-WEB01**; fixes H1 and C1 are applied and committed; a fresh resource check and explicit approvals are still required. Four services are blocked by RAM, one by dependencies, one is not ready. |
| Host now | 768 MiB available of 16,074 MiB; Docker Desktop engine **not running**; WSL distros all `Stopped`; Windows 11 **Home**. |

Git state *at the time of the original audit*: branch `master`, one commit (`278d1e3`), **no remote** (so the two GitHub workflows have never run). Uncommitted *then*: 6 modified files (frontend a11y work and its docs) and 1 untracked test (`tests/phase_21/test_frontend_a11y.py`). Nothing was staged, reset, or discarded.

## 2. Phase-by-phase completion and verification

Legend: states follow `docs/project/project-status.md` and the Phase 21 reports. `STATICALLY_VALIDATED` = offline checks only. "Real system" = something was actually executed on the host (not just parsed).

| Phase | Purpose | Delivered | Test evidence | Real-system run | Missing verification | Depends on |
|---|---|---|---|---|---|---|
| 00 | Architecture baseline | `architecture/`, hybrid validation | `docs/testing/hybrid-architecture-validation.md`; `final_validation.py` | no | cross-document consistency (see section 4) | all later phases |
| 01 | SGAI-LNX01 Linux tools | `linux/SGAI-LNX01/` (scripts, 4 bash tests) | phase-01 report; `bash -n` PASS (24 scripts) | read-only WSL observation (Ubuntu 24.04.3) | bash test scripts not re-run in this audit (`NOT_RUN`) | WSL2 |
| 02 | Docker design/inventory | `docker/` templates, read-only inventory scripts | phase-02 report; `docker compose config` PASS for 3 files | Engine 28.3.2 observed at the time; **engine not running now** | any container behaviour | Docker Desktop |
| 03 | Network design | `network/config/network-plan.json`, validator + test | validator `VALID`, test PASS | no (fictional `10.30.0.0/16`) | collision check against the real network | none |
| 04 | SGAI-WEB01 web/UI | `web/nginx/*`, Compose, portal | `test_web_static.py`, `test_web_ui.py` PASS | no | `nginx -t`, real headers, health endpoint | 02 |
| 05 | PostgreSQL design | `database/`, `docker/compose/database` | validator + test PASS | no | image start, init, roles, backup | 02, 08 |
| 06 | IAM / AD design | `identity/` | validator + test PASS | no | any DC, DNS, LDAP/Kerberos test | 03, 11 |
| 07 | Monitoring design | `monitoring/` configs, 6 dashboards | validator + test PASS | no | `promtool`/Grafana load; configs never loaded | 02, 05 |
| 08 | Backup / DR design | `backup/` | validator + test PASS | no | any backup or restore | 05 |
| 09 | Automation design | `automation/` | test PASS; CI job defined; `bash -n`/`py_compile` PASS | no | Ansible not installed; playbooks never run | 01 |
| 10 | Cybersecurity design | `security/` | validator + test PASS | no | no scan, no hardening applied | 03-09 |
| 11-20 | Virtualization, K8s, MLOps, data, cloud, ops, SecOps, platform, portal, integration | `architecture/` docs, YAML/JSON examples, `docs/training/advanced/` | phase reports; `tests/final_validation.py` (file presence, JSON parse) | no | **no dedicated executable tests**; manifests never parsed by a Kubernetes tool | 00-10 |
| 21 | Operational deployment | `operations/phase-21/`, `ai/phase-21-demo/`, portal, reports | `test_operational.py`, `test_frontend*.py` PASS | **yes, only the local synthetic ML batch** and read-only resource/port checks | Docker/WSL server inventory (now partly answerable), web/DB/monitoring, backup | 21.0 → approvals |

Phase 21 sub-steps as recorded in `docs/operations/` and the tracker:

| Step | Record | State |
|---|---|---|
| 21.0 read-only audit | `phase-21-predeployment-audit.md` | done (its "no commits exist" line is historical; one commit exists now) |
| 21.1 resource monitor, registry | `operations/phase-21/` | done (no 21.1 report file) |
| 21.2 web deployment | `phase-21-web-deployment.md` | `AWAITING_APPROVAL` |
| 21.3 database deployment | `phase-21-database-deployment.md` | `AWAITING_APPROVAL` |
| 21.4 monitoring deployment | `phase-21-monitoring-deployment.md` | `BLOCKED_RESOURCE_LIMIT` |
| 21.5 backup/restore | no report file; evidence index says `NOT_RUN` | `NOT_RUN` |
| 21.6 automation validation | `phase-21-automation-validation.md` | `CONFIGURED` / partial `NOT_RUN` |
| 21.7 AI/ML | `phase-21-ai-ml-implementation.md` | `HEALTHY` (local batch/handler test only) |
| 21.8-21.9 platform / security | `phase-21-platform-readiness.md`, `phase-21-security-validation.md` | file-level only |

### Naming collision (recorded, not resolved)

The label "21.x" is used for two different things:

| Label | Meaning in `docs/operations/` | Meaning in the user's prompts |
|---|---|---|
| 21.2 | Web Deployment (`AWAITING_APPROVAL`) | "Frontend implementation" |
| 21.3 | Database Deployment (`AWAITING_APPROVAL`) | "Frontend quality / accessibility audit" |
| 21.4 | Monitoring Deployment (`BLOCKED_RESOURCE_LIMIT`) | "Final repository audit & deployment readiness" (this report) |

Evidence of the overlap: the frontend reports are named `phase-21-frontend-*` and carry an explicit "not the 21.3 database step" note; the portal's own Phase 21 step list uses the deployment meaning. This report uses the deployment meaning for step numbers and calls this task "the final audit".

## 3. Test results

Detail in [final-audit-validation.md](../testing/final-audit-validation.md). Summary:

| Group | Result |
|---|---|
| 13 Python test files (phase 03-10, 21, final integration, incl. new a11y test) | PASS (working tree) |
| 6 offline validators (network, identity, backup, monitoring, security, database) | PASS (`VALID`) |
| `py_compile` 28 files, `bash -n` 24 scripts, PowerShell AST 7 scripts, YAML 15 files, JSON 17 files | PASS |
| `docker compose config -q` (web, database, monitoring) | PASS (client only; daemon not needed) |
| Secret-pattern scan including ignored files; sensitive file names | PASS (no hits) |
| Clean-clone run of the same tests | **3 FAIL** (final integration, frontend, operational) |
| Real Nginx, Docker, DB, backup, scans, screen readers, Safari | `NOT_RUN` |

## 4. Architectural inconsistencies

None of these is caught by the existing tests (they check file presence and strings). The architecture was **not** redesigned.

| ID | Inconsistency | Where | Impact |
|---|---|---|---|
| A1 | SGAI-BKP01 has IP `10.30.80.10` in `network/config/network-plan.json` but `architecture/backup-architecture.md` says IP and DNS are `NOT_DEFINED`; the portal follows the document. | network plan vs backup doc | wrong or missing address at deploy time |
| A2 | Backup tool undecided: Restic is "primary candidate" (`backup/README.md`), inventory says "PBS or Linux", firewall rule FW-004 allows port 8007 (PBS), project-status lists Restic/Borg/PBS. | backup docs, network plan | firewall rule fits a tool that may not be chosen |
| A3 | AI-to-database model: FW-003 allows AI & Research -> Database TCP 5432, but the database Compose network is `internal: true` with no published port, so no host-side client (SGAI-AI01 runs on the host/WSL) can reach it. | network plan vs compose | design flow cannot be realised as written |
| A4 | DNS: Nginx answers `web/app/api/health.ad.serumayged.test`; the DNS plan has `sgai-web01.ad.serumayged.test` and no `web`/`app`/`api`/`health` records. No records at all for NET01, BKP01, CLD01, K8S01. | `web.conf`, network plan | names used by the server config do not resolve in the plan |
| A5 | Firewall rule set is five allows plus default deny. Missing flows implied elsewhere: Corporate -> DC01 DNS/Kerberos/LDAP, monitoring scrapes, DMZ -> application/DB, VPN. The architecture table says Corporate needs "approved DNS". | network plan vs network-architecture | incomplete policy |
| A6 | Server count: the task and portal say 11 logical servers; docs also define SGAI-SEC01 (final architecture) and SGAI-AUTO01 (automation architecture), neither in `server-inventory.md`. | architecture docs | inventory incomplete or count ambiguous |
| A7 | Resource specs disagree: K8S01 is 4 vCPU / 8192 MiB / 60 GiB in `virtualization/vm-inventory/logical-vms.yaml` but 2 vCPU / 2-4 GB in the inventory, architecture and `resource-quota.yaml` (4 GiB limits); CLD01 4 GiB vs "provider-dependent"; WEB01 256 MB (inventory) vs 128 MiB (Compose). 8 GiB also exceeds the ~7.6 GiB Docker budget. | virtualization vs inventory | planning numbers cannot all be right |
| A8 | Placement: WEB01 is "Lab services" in the server inventory but DMZ VLAN 60 (`10.30.60.10`) in the network plan and project-status. | inventory vs network | zone ambiguity |
| A9 | Hypervisor: DC01, NET01 and the "separate VM host" assume Proxmox VE or Hyper-V; the host is Windows 11 Home (`EditionID` `CoreSingleLanguage`), where the Hyper-V host role is not offered (per Microsoft's edition documentation; not tested on this machine). No alternative (VirtualBox/VMware) is chosen or installed. | virtualization docs vs host | VM-based servers have no host |
| A10 | Status vocabulary is split between two sets (`STATICALLY_VALIDATED`/`LAB_VALIDATED`/`DESIGNED`/`PLANNED` vs `AWAITING_APPROVAL`/`BLOCKED_RESOURCE_LIMIT`/`NOT_RUN`/`HEALTHY`/`CONFIGURED`); no glossary defines how they relate. | project-status vs Phase 21 | the same server reads differently in different documents |

**Resolution status (2026-11-16):** A1, A2, A3 (as a design decision), A4, A5, A6, A7, A8 and A9 were decided in `architecture/architecture-decisions/architecture-decision-register.md` (ADR-P21-001...009, approved by the owner) and applied to the documents, the plan and the validator; A10 (status vocabulary) is addressed by the central status table in `docs/project/project-status.md`. Open: the real-network collision check for `10.30.80.10`, the FW-004 direction, installing/testing Restic, and any runtime verification.

Consistent (checked): `10.30.0.0/16` and the nine /24 VLAN subnets match across the IP plan, VLAN design and JSON; DC01 `.10`, LNX01 `.11`, MON01 `.12`, AI01 `.13`, MLO01 `.14`, DB01 `10.30.50.10`, WEB01 `10.30.60.10`; domain `ad.serumayged.test` / NetBIOS `SERUMAYGED` in DNS, identity and AD docs; Docker network names `sgai_web_net` / `sgai_db_net` / `sgai_mon_net` and project names across Compose, registry and docs; server statuses in the portal match `project-status.md` and the Phase 21 reports.

## 5. Security findings

| ID | Severity | Finding |
|---|---|---|
| S1 | Medium | Real Nginx delivery of the CSP and other headers is **unverified** (`nginx -t` and real responses `NOT_RUN`). The browser CSP check was a simulation with the same four header values. |
| S2 | Medium | Monitoring Compose: Grafana has no admin password/provisioning (image default credentials), no healthchecks, no `cap_drop`/`security_opt` on any of the three services. Network is `internal`, which limits exposure. |
| S3 | Medium | Database Compose: `restart: unless-stopped` (auto-starts with Docker Desktop); no TLS; password only via untracked local env (sound). |
| S4 | Medium | AI demo: `/predict` has no authentication and reloads the model with `joblib.load` on each request (pickle deserialization: safe only for the self-generated artifact; artifact path is not integrity-checked). Loopback-only if ever started. |
| S5 | Low | Images are tag-pinned, not digest-pinned; no vulnerability scan (Trivy), SBOM or signature check run. |
| S6 | Low | No `Permissions-Policy` / COOP headers; HSTS omitted by design until TLS exists; the TLS snippet is included at `http` level but has no listener. |
| S7 | Low | Workflows pin actions by tag (`actions/checkout@v4`), not commit SHA; `automation-validation.yml` has no explicit Python setup step. |
| S8 | Info | **No secrets found**: pattern scan over the whole tree including ignored files; only `*.env.example` placeholders; no keys, certificates, databases or model weights tracked; no Supabase/fitlog reference under `web/` or in executed commands. |

Docker and WSL evidence relevant to protected resources: Docker server inventory was **not** read this time (engine not running); nothing about the `fitlog` Supabase containers was listed or touched.

## 6. Resource constraints (re-measured read-only, 2026-11-09)

| Resource | Earlier snapshot | This audit | Note |
|---|---|---|---|
| RAM available | ~460 MiB | **768 MiB** of 16,074 MiB (project's own `resource-monitor.py`, same metric); CIM free-physical 818-855 MiB | varies with what is open (editor, 4+ browser processes) |
| CPU | 20 logical | 14 cores / 20 logical, ~37% load at sample time | i7-12700H |
| Disk (C:) | 155,528 MiB free | **147,105 MiB** free (143.7 GiB of 952 GiB) | 8 GiB less than the earlier snapshot |
| GPU | `NOT_RUN` | RTX 3050 Laptop, 4096 MiB total, 3962 MiB free, 61 C (read via `nvidia-smi`) | CUDA/DCGM compatibility still `NOT_DEFINED` |
| Docker | client 28.3.2 | client 28.3.2; **engine not running** (named pipe missing) | server inventory unavailable |
| WSL | access denied earlier | readable now: `Ubuntu`, `Ubuntu-24.04`, `docker-desktop`, all `Stopped` (WSL2); a `vmmemWSL` process is present | distros were not started |
| Ports | 8088 free | 8088, 8080, 5432, 9090, 3000, 3100, 5000, 8000 not listening | |
| Tools | n/a | present: Docker CLI, kubectl (Docker Desktop's), git, node, python 3.12 (sklearn, fastapi, uvicorn, joblib, torch), nvidia-smi. **Absent:** nginx, psql/pg_dump, restic, borg, ansible, k3s, helm, kind, terraform/tofu, mlflow, VirtualBox/VMware | |

Consequence: with 768 MiB available, the 1 GiB database limit, the ~896 MiB monitoring limits, any 2-4 GB VM or k3s, and AI model serving are all blocked; only the 128 MiB web container and the local ML demo fit, and Docker Desktop's own VM overhead has not been measured.

## 7. Deployment readiness (summary)

Full matrix with requirements, ports, dependencies, risks, rollback, missing validation and preconditions: [deployment-readiness-matrix.md](deployment-readiness-matrix.md).

| Service | Status |
|---|---|
| SGAI-WEB01 | `READY_FOR_REVIEW` (conditional on fixes H1, C1) |
| SGAI-DB01 | `BLOCKED_RESOURCE_LIMIT` |
| SGAI-MON01 | `BLOCKED_RESOURCE_LIMIT` |
| SGAI-BKP01 | `BLOCKED_DEPENDENCY` |
| SGAI-AI01 | `READY_FOR_REVIEW` (local, non-Docker, loopback only) |
| SGAI-MLO01 | `NOT_READY` |
| SGAI-DC01 | `BLOCKED_RESOURCE_LIMIT` |
| SGAI-K8S01 | `BLOCKED_RESOURCE_LIMIT` |

## 8. Defects and technical debt

Critical / high (each verified by reading the configuration or running a check; none requires a runtime to confirm except where stated):

| ID | Severity | Defect | Evidence | Suggested fix (not applied) |
|---|---|---|---|---|
| C1 | **Critical - FIXED (Phase 21.5; committed in `a3e28ff`)** | `.gitignore` line `data/` matches the repo-root `data/` (design files `README.md`, `pipelines/synthetic-orders.json`, `quality/rules.json`) **and** `web/nginx/html/data/phase-21-status.json`. They exist locally but are not in the commit. A clean clone fails `tests/final_validation.py` (the only job of `offline-validation.yml`), `test_frontend.py` and `test_operational.py`, and the portal's evidence link would 404. | `git check-ignore -v`; clone of `278d1e3` run in scratch | narrow the rule (e.g. `database/data/` and `docker/**/data/` already exist), then add the four files in a commit |
| H1 | High - **FIXED statically (Phase 21.5; not run on real Nginx)** | Web Compose healthcheck calls `http://127.0.0.1:8080/healthz`, but `/healthz` is defined only for `server_name health.ad.serumayged.test`; any other Host falls to `default_server` -> `return 444`. The container would report `unhealthy`, and the portal is not reachable at `127.0.0.1:8088` without the right `Host` header. | `web/nginx/conf.d/*.conf`, compose healthcheck (server selection logic; runtime `NOT_RUN`) | healthcheck with `--header='Host: health.ad.serumayged.test'`, or a localhost server block |
| H2 | High - **FIXED statically (Phase 21.7; not run)** | Database Compose uses `cap_drop: ["ALL"]` with the stock `postgres` image, whose entrypoint needs CHOWN/DAC_OVERRIDE/FOWNER/SETGID/SETUID on first initialisation; expected to fail at start (known behaviour of the image; not run). Also: no config mount (planned `shared_buffers` etc. are not applied) and no client path (A3). | compose file | decide after review: add the minimal caps, or run as `postgres` on a pre-owned volume |
| H3 | High - **FIXED statically (Phase 21.7; not run)** | Monitoring Compose is incomplete: no rule mount while `prometheus.yml` expects `/etc/prometheus/rules/*.yml`; `alertmanager.yml` has no service; scrape targets `node-exporter`/`postgres-exporter` do not exist; no retention flag (default 15 d vs planned 3 d); no Grafana volume/provisioning. | compose + `prometheus.yml` | complete before any approval |
| H4 | High (environmental) | Available RAM 768 MiB; Docker engine stopped. | section 6 | close applications / cap WSL memory (a Windows setting: user action) |

Medium / low debt:

| ID | Item |
|---|---|
| D1 | Stale status documents: `README.md` ("Phases 00-20 are complete", no mention of Phase 21 or the operations portal; `web/` described as a landing page), `docs/project/project-status.md` ("runtime implementation is not in progress"), `docs/web-ui-design.md` (describes the superseded landing page), and the master tracker (current phase 20; updated by this audit). Not edited, as only the four report files were in scope. |
| D2 | Test strategy: most suites assert file presence or strings; phases 11-20 have no executable validator; nothing checks cross-document consistency (section 4 passes all tests). CI covers `final_validation.py` and phase 09 only; the frontend tests, phase 04-10 tests, YAML/JSON and PowerShell checks are not in CI; and with no remote CI has never run. |
| D3 | No `.gitattributes`: index is LF (good) but local `core.autocrlf=true` rewrites the working tree to CRLF and shell scripts are mode 100644. Add `*.sh text eol=lf`. |
| D4 | Rollback records: registry covers only 3 services; "rollback" is `stop`, which leaves containers and networks; a scoped `down` (never `-v`) is not documented. |
| D5 | Registry/evidence gaps: `ai/phase-21-demo/artifacts/*` is gitignored, yet the evidence index cites `evaluation.json`; reproducible with `train.py`, not archived. The portal's recorded RAM snapshot (460 MiB) is now superseded (labelled as recorded). |
| D6 | `.claude/launch.json` (loopback preview definition) is tracked; harmless, keep or ignore deliberately. |
| D7 | 38 shorthand file names in docs are not resolvable paths (0 broken Markdown links in 346 files). Mixed Turkish/English documentation. |
| D8 | Frontend: real screen readers, axe/Lighthouse, Safari, Firefox JavaScript behaviour untested; data in the portal is hand-maintained. |

## 9. NOT_RUN operations (not executed by design or by environment)

Docker image pull, container, network and volume creation; Nginx (`nginx -t`, serving, headers); PostgreSQL start/init; Prometheus/Grafana/Loki load; Restic/any backup or restore; Ansible apply; AD/LDAP/DNS creation; hypervisor/VM; k3s/Kubernetes (including `kubectl` dry-runs); MLflow; Uvicorn bind; vulnerability and image scans; Linux bash test scripts of Phase 01 (not re-run); real CSP delivery; Safari; Firefox JavaScript; screen readers; GPU workloads; CI (no remote).

## 10. Recommended next steps (in order; each needs the user's decision)

1. ~~Fix repository integrity (C1)~~ **Done in Phase 21.5** (rules and staging); **remaining: review and commit** the staged files together with the other pending work, then re-run a real `git clone` check.
2. ~~Fix H1~~ **Done statically in Phase 21.5** (with regression tests for both); **remaining: review H2/H3.**
3. **Refresh stale documents** (D1) and decide the A1-A10 questions (BKP01 IP, backup tool, DNS names, firewall flows, server count, resource specs, hypervisor).
4. **Create a remote** so CI runs, and extend CI with the frontend and phase 04-10 tests.
5. **Deployment, if approved:** one service at a time, starting with SGAI-WEB01 (see the matrix), with a fresh resource check immediately before.

## Conclusion

- **Repository integrity:** working tree consistent and fully passing; **committed state is broken** for a fresh checkout (C1).
- **Overall tests:** all PASS on the working tree; 3 FAIL on a clean clone.
- **Critical errors:** C1 (fixed in Phase 21.5 and committed). **Deployment blockers:** H2/H3 (database/monitoring designs), H4 (RAM, engine stopped), A9 (no VM host), missing tooling for backup/MLOps/K8s; H1 fixed statically.
- **First deployment candidate:** SGAI-WEB01, alone.
- **Approvals needed before any deployment:** starting Docker Desktop; pulling `nginx:1.27.5-alpine`; creating `sgai_web_net` and the `sgai-web-nginx` container; publishing `127.0.0.1:8088`; repository edits for H1/C1 and the commit; any Windows/WSL memory-cap change.

No deployment stage was started.
