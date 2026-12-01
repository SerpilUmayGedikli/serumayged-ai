# Project Development Status

## Project overview

SERUMAYGED AI Technologies is a zero-additional-budget, open-source-first hybrid Enterprise Infrastructure & AI Data Center laboratory. Logical names and static configurations are not deployed services.

## Company architecture and current development status

Windows 11 + WSL2 Ubuntu and Docker Desktop are the local lab boundary. The private design domain is `ad.serumayged.test`. All heavy profiles are sequential due to 16 GB host RAM, 4 GB VRAM and about 7.6 GiB Docker memory.

| Phase | Purpose | Evidence / status | Runtime status |
|---|---|---|---|
| 00 | architecture baseline | `architecture/`, hybrid validation | STATICALLY_VALIDATED |
| 01 | SGAI-LNX01 Linux tools | `linux/SGAI-LNX01`, phase-01 report | LAB_VALIDATED tools; no server deployment |
| 02 | Docker design/inventory | `docker/`, phase-02 report | STATICALLY_VALIDATED |
| 03 | network design | `network/`, phase-03 report | STATICALLY_VALIDATED fictional design |
| 04 | SGAI-WEB01 static design/UI | `web/`, phase-04 and UI reports | STATICALLY_VALIDATED; not deployed |
| 05 | PostgreSQL design | `database/`, phase-05 report/tests | STATICALLY_VALIDATED; not deployed |
| 06 | IAM/AD design | `identity/`, phase-06 report/tests | STATICALLY_VALIDATED; no DC/account/GPO |
| 07 | monitoring design | `monitoring/`, phase-07 report/tests | STATICALLY_VALIDATED; no stack/exporter |
| 08 | backup/storage/DR design | `backup/`, phase-08 report/tests | STATICALLY_VALIDATED; no backup/restore |
| 09 | automation design | `automation/`, phase-09 report/tests | STATICALLY_VALIDATED; no apply/remote connection |
| 10 | cybersecurity design | `security/`, phase-10 report/tests | STATICALLY_VALIDATED; no scan/remediation |
| 11 | virtualization/compute design | `virtualization/`, phase-11 report | STATICALLY_VALIDATED; no hypervisor/VM |
| 12 | Kubernetes orchestration design | `kubernetes/`, phase-12 report | STATICALLY_VALIDATED; no cluster |
| 13 | AI/ML and MLOps skeleton | `ai/`, phase-13 report | STATICALLY_VALIDATED; no model/data/runtime |
| 14 | data platform design | `data/`, phase-14 report | STATICALLY_VALIDATED; no data service |
| 15 | cloud/hybrid/IaC design | `cloud/`, `infrastructure/`, phase-15 report | STATICALLY_VALIDATED; no provider/apply |
| 16 | advanced operations design | `operations/`, phase-16 report | STATICALLY_VALIDATED; no host/network change |
| 17 | security operations design | `security/soc/`, phase-17 report | STATICALLY_VALIDATED; no SOC/scan/remediation |
| 18 | platform engineering | `development/`, phase-18 report | STATICALLY_VALIDATED; no release/deploy |
| 19 | central operations portal | `web/`, phase-19 report | STATICALLY_VALIDATED; no backend/live data |
| 20 | final integration | final architecture/report/test | STATICALLY_VALIDATED; no runtime integration |
| 21 | operational readiness (audit, remediation, portal) | `operations/phase-21/`, `docs/operations/phase-21*.md`, `docs/testing/phase-21*.md` | IN_PROGRESS; only the local synthetic ML demo was executed; Docker/PostgreSQL/Nginx/monitoring `NOT_RUN`; nothing DEPLOYED |

No phase or service is DEPLOYED. The design/documentation program (phases 00-20) is complete. Phase 21 (operational readiness) is in progress: read-only audits, a static operations portal, audit remediations C1/H1 (committed) and H2/H3 (committed, static only) and a local synthetic ML demo exist; every deployment step is `AWAITING_APPROVAL`, `BLOCKED_RESOURCE_LIMIT` or `NOT_RUN`.

### Repository and release status (central pointer, Phase 21.10)

Repository: public on GitHub since 2026-12-01 (pushed privately first the same day; before that it was local only, with no remote); all release decisions REL-01 ... REL-07 are taken. Release decisions, the release checklist and the privacy findings: `docs/project/public-repository-readiness.md`. Architecture decisions and their status (`ADR-P21-001...009` APPROVED and applied; `ADR-P21-010` flow direction and `ADR-P21-011` Restic planning prerequisites APPROVED on 2026-12-01, nothing installed): `architecture/architecture-decisions/README.md`. Local deployment checklist: `docs/project/deployment-readiness-matrix.md`. Git history and test status are always read from `git log` and a fresh clone rather than copied into documents.

### Current service state (consolidated 2026-11-09, Phase 21.8)

This is the single status table; details and evidence: `docs/project/deployment-readiness-matrix.md` and `docs/project/final-audit-report.md`. Labels: `DESIGNED`/`PLANNED` (written only), `STATICALLY_VALIDATED` (offline checks only), `READY_FOR_REVIEW`, `BLOCKED_RESOURCE_LIMIT`, `BLOCKED_DEPENDENCY`, `NOT_READY`, `NOT_RUN` (no runtime evidence), `DEPLOYED` (none).

| Server | Configuration | Deployment gate | Runtime evidence | DEPLOYED |
|---|---|---|---|---|
| SGAI-LNX01 | LAB_VALIDATED tools (WSL2 identity, not a server); Phase 21.21 admin toolkit `TESTED_WITH_FIXTURES` (`linux/SGAI-LNX01/docs/linux-admin-toolkit.md`) | NOT_APPLICABLE | read-only WSL observation only (Phase 01); the 21.21 toolkit was not run on WSL or a server | no |
| SGAI-WEB01 | STATICALLY_VALIDATED (Nginx + portal; rollback record and health_check statically tested, Phase 21.20) | READY_FOR_REVIEW (the Phase 21.13/21.15 gate stayed `BLOCKED_DEPENDENCY`: Docker engine not running) | NOT_RUN | no |
| SGAI-DB01 | STATICALLY_VALIDATED (PostgreSQL Compose, non-root) | BLOCKED_RESOURCE_LIMIT | NOT_RUN | no |
| SGAI-MON01 | STATICALLY_VALIDATED (Prometheus + Grafana); Loki RUNTIME_PARTIAL (Phase 21.23); log pipeline (Alloy v1.22.0, Grafana Loki datasource) PIPELINE_PARTIAL (Phase 21.24) | BLOCKED_RESOURCE_LIMIT | Loki only: run once on 2026-11-17 (verify-config, effective config, compactor/retention run, push/query, persistence; HTTP from inside the container only), then stopped and removed (`docs/testing/phase-21.23-loki-runtime-verification.md`); Prometheus and Grafana NOT_RUN | no |
| SGAI-DC01 | DESIGNED | BLOCKED_RESOURCE_LIMIT | NOT_RUN | no |
| SGAI-NET01 | PLANNED | BLOCKED_DEPENDENCY | NOT_RUN | no |
| SGAI-BKP01 | PLANNED | BLOCKED_DEPENDENCY | NOT_RUN (no backup or restore ever run) | no |
| SGAI-AI01 | DESIGNED | READY_FOR_REVIEW (local, no Docker) | synthetic demo trained and handler-tested locally; serving NOT_RUN | no |
| SGAI-MLO01 | DESIGNED | NOT_READY | NOT_RUN | no |
| SGAI-CLD01 | PLANNED (optional) | NOT_APPLICABLE | NOT_RUN | no |
| SGAI-K8S01 | PLANNED | BLOCKED_RESOURCE_LIMIT | NOT_RUN | no |

Re-measurement 2026-11-16 19:50 (+03:00, Phase 21.13, read-only): 2,640 MiB RAM available of 16,074 MiB, 138,013 MiB disk free, Docker Desktop engine **not running**, all WSL distributions stopped, ports 8088/8080/5432/9090/3000/3100 not listening (`operations/phase-21/environment-inventory/phase-21.13-resource-snapshot.json`). SGAI-WEB01 deployment gate result: `BLOCKED_DEPENDENCY` (engine not running; `docs/testing/phase-21.13-post-commit-resource-deployment-gate.md`). The `BLOCKED_RESOURCE_LIMIT` labels in the table above were assigned with the 2026-11-09 measurement and have not been re-evaluated service by service; RAM varies with open applications and Docker's own overhead is unmeasured.

Earlier host facts used for the gates (measured read-only on 2026-11-09): Windows 11 Home, 16 GiB RAM with 768 MiB available at the time, Docker Desktop engine not running, WSL distributions stopped.

## Logical server inventory

All entries are logical identities, not separate VMs/physical servers. There are 11 logical servers and 2 logical roles (SGAI-SEC01, SGAI-AUTO01; hosted on SGAI-LNX01, ADR-P21-008).

| Server | Role / planned zone | Dependencies / controls | Resource profile / status |
|---|---|---|---|
| SGAI-LNX01 | WSL2 Linux lab | least privilege, SSH keys, future node exporter | Infrastructure; LAB_VALIDATED tools |
| SGAI-WEB01 | DMZ web/reverse proxy | private backend policy, headers/TLS placeholders | low resource; STATICALLY_VALIDATED |
| SGAI-DB01 | VLAN 50, planned `10.30.50.10` | private `sgai_db_net`, PostgreSQL roles, backup/exporter later | DB profile; STATICALLY_VALIDATED |
| SGAI-MON01 | Server VLAN 20, planned `10.30.20.12` | private telemetry, separate monitoring identity | monitoring profile; STATICALLY_VALIDATED |
| SGAI-DC01 | Server VLAN 20, planned `10.30.20.10` | planned DNS/AD, audit, no public exposure | Windows Server profile; DESIGNED |
| SGAI-NET01 | network edge lab | isolated NICs/config export | later VM; PLANNED |
| SGAI-BKP01 | Backup VLAN 80, planned `10.30.80.10` | encrypted storage/restore tests; Restic primary candidate | later storage; PLANNED |
| SGAI-AI01 | Server VLAN 20, planned `10.30.20.13` | isolated environments/artifacts | AI profile; DESIGNED |
| SGAI-MLO01 | Server VLAN 20, planned `10.30.20.14` | PostgreSQL/filesystem later (MLOps metadata) | AI/MLOps profile; DESIGNED |
| SGAI-CLD01 | optional free remote lab | verified availability, SSH/VPN | optional; PLANNED |
| SGAI-K8S01 | k3s lab | isolated minimal cluster | Kubernetes profile; PLANNED |

## Technology inventory

| Category | Technology / purpose | Phase | Status / installation requirement |
|---|---|---|---|
| OS | Windows 11, WSL2 Ubuntu | 00–01 | LAB_VALIDATED host/lab |
| Containers | Docker Desktop, Compose | 02 | existing single Engine; no new runtime deployment |
| Network | RFC1918/VLAN/OPNsense/WireGuard | 03 | DESIGNED; firewall/switch later |
| Web | Nginx | 04 | STATICALLY_VALIDATED config; image/runtime later |
| Database | PostgreSQL, Psycopg | 05 | STATICALLY_VALIDATED design; runtime/packages later |
| IAM | Samba AD candidate / Windows AD reference, SSSD | 06 | DESIGNED; isolated VM and compatibility test later |
| Monitoring/logging | Prometheus, Grafana, Loki, Alloy, exporters | 07 | STATICALLY_VALIDATED; profile-selected deployment later |
| Backup/storage | pg_dump; Restic (primary candidate); Borg/PBS evaluated alternatives only; ZFS/NFS | 05 / future | PLANNED |
| AI/ML/MLOps | PyTorch, sklearn, Transformers, Qdrant, MLflow, FastAPI | 00 | DESIGNED; isolated envs and constrained execution |
| Automation/CI | Ansible, Git/GitHub CI/CD | 00 / future | PLANNED |
| Security | threat model, risk register, baseline/IR/compliance mapping | 10 | STATICALLY_VALIDATED design; no scan or remediation |

All listed options have free/open-source baselines. Optional Colab/Kaggle availability is not guaranteed.

## Technical debt and known limitations

- All Compose, dashboards, alerts and service configurations are static; no runtime health/security proof exists.
- Nginx binary/runtime, PostgreSQL migration/parser, backup/restore, AD/LDAP/Kerberos and monitoring stack tests are NOT_RUN.
- WSL-mounted project files do not reliably preserve POSIX permission bits.
- GPU/DCGM compatibility for the RTX 3050 Laptop GPU is NOT_DEFINED.
- One planned DC is not high availability; RPO/RTO, retention thresholds, alert receivers and secret-store selection are NOT_DEFINED.
- Existing non-SERUMAYGED Supabase/fitlog resources are protected and outside scope.

## Security, resource allocation and deployment readiness

No credentials, private keys, datasets, weights, dumps or local runtime data belong in Git. One Docker Engine only; never assume all services can run together. The repository is **not deployment-ready**: each future deployment needs image review, secrets, isolated/private binding, backup/retention, profile selection, change approval and rollback.

## Pending roadmap (historical)

> Historical candidate list written before Phases 08-21 were delivered; its phase numbers do not match the phase table above. Use the phase table and the service state table for current status.

| Candidate phase | Prerequisites |
|---|---|
| 08 Backup, Storage & DR | approved storage, encryption, retention, restore-test plan |
| 09 Automation & Configuration | approved target boundary and inventory |
| 10 Cybersecurity | threat model, owner-approved scan scope |
| 11 Virtualization & Private Cloud | supported separate host and capacity |
| 12 Kubernetes | resource profile, isolated cluster plan |
| 13 AI/ML Infrastructure | environment lockfiles, small data, GPU verification |
| 14 MLOps & Model Serving | DB/identity/monitoring designs and resource review |
| 15 CI/CD & GitOps | remote repository/secret/runner approval |
| 16 Enterprise Integration | individual runtime validations and recovery evidence |
