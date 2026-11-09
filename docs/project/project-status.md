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

No phase is DEPLOYED. The design/documentation program is complete; runtime implementation is not in progress.

## Logical server inventory

All entries are logical identities, not separate VMs/physical servers.

| Server | Role / planned zone | Dependencies / controls | Resource profile / status |
|---|---|---|---|
| SGAI-LNX01 | WSL2 Linux lab | least privilege, SSH keys, future node exporter | Infrastructure; LAB_VALIDATED tools |
| SGAI-WEB01 | DMZ web/reverse proxy | private backend policy, headers/TLS placeholders | low resource; STATICALLY_VALIDATED |
| SGAI-DB01 | VLAN 50, planned `10.30.50.10` | private `sgai_db_net`, PostgreSQL roles, backup/exporter later | DB profile; STATICALLY_VALIDATED |
| SGAI-MON01 | Server VLAN 20, planned `10.30.20.12` | private telemetry, separate monitoring identity | monitoring profile; STATICALLY_VALIDATED |
| SGAI-DC01 | Server VLAN 20, planned `10.30.20.10` | planned DNS/AD, audit, no public exposure | Windows Server profile; DESIGNED |
| SGAI-NET01 | network edge lab | isolated NICs/config export | later VM; PLANNED |
| SGAI-BKP01 | backup zone | encrypted storage/restore tests | later storage; PLANNED |
| SGAI-AI01 | AI compute | isolated environments/artifacts | AI profile; DESIGNED |
| SGAI-MLO01 | MLOps metadata | PostgreSQL/filesystem later | AI/MLOps profile; DESIGNED |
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
| Backup/storage | pg_dump, Restic/Borg, PBS/ZFS/NFS | 05 / future | PLANNED |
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

## Pending roadmap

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
