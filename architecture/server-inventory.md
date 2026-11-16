# Logical Server Inventory

All entries are logical identities and start in **Planned** state. The naming form is `SGAI-<UPPERCASE-ALPHANUMERIC-ROLE><two-digit-number>`; the alphanumeric role keeps the required `SGAI-K8S01` identity valid.

| Server | Purpose / environment | OS | Zone | Resources | Dependencies | Controls, monitoring, backup |
| --- | --- | --- | --- | --- | --- | --- |
| SGAI-LNX01 | Linux administration; WSL2/container host | Ubuntu | Lab services | 1–2 vCPU, 1–2 GB | WSL2, Git | least privilege, SSH keys; node/exporter later; config in Git |
| SGAI-WEB01 | Nginx reverse proxy | Ubuntu container | DMZ VLAN 60 / 10.30.60.0/24 (design; `network/config/network-plan.json`) | 0.25 vCPU, 256 MB | Docker network, TLS dev certs | deny by default; Prometheus metrics; versioned config |
| SGAI-DB01 | PostgreSQL relational data service (planned; MySQL not selected) | Ubuntu container | Database VLAN 50 / 10.30.50.0/24 | 0.75 CPU, 1 GB planned limit | `sgai_db_net`, `sgai_db_data`, approved clients | no host port; least-privilege roles; exporter/backup later |
| SGAI-MON01 | Prometheus, Grafana, Loki | Ubuntu containers | Observability | 1 vCPU, 1–2 GB | Docker volumes | local-only access; retention caps; backup dashboards/config |
| SGAI-DC01 | Planned AD DS/DNS identity service; domain `ad.serumayged.test` | Windows Server or Samba AD VM, later | Server VLAN 20 / 10.30.20.0/24 | 2 vCPU, 3–4 GB | isolated virtual network, planned 10.30.20.10 | no public exposure; audit logs; VM/config backup |
| SGAI-NET01 | OPNsense firewall lab | OPNsense VM, later | Network edge | 1–2 vCPU, 1–2 GB | two isolated virtual NICs | deny inbound; config export; syslog/metrics |
| SGAI-BKP01 | backup/recovery services | Linux/WSL with Restic (primary candidate, ADR-P21-002; PBS only if a separate Proxmox host is ever chosen), later | Backup VLAN 80 / 10.30.80.10 (PLANNED, ADR-P21-001) | 1–2 vCPU, 1–2 GB + storage | separate storage target | encryption, restore tests; backup catalog |
| SGAI-AI01 | training and model serving | WSL2 / containers | Server VLAN 20 / 10.30.20.13 (AI workloads, ADR-P21-005) | 2–6 CPU threads, 4–8 GB during use | Python env, CUDA-compatible stack | isolated envs; GPU metrics; artifacts outside Git |
| SGAI-MLO01 | MLflow, registry/evaluation | containers | Server VLAN 20 / 10.30.20.14 (MLOps, ADR-P21-005) | 1 vCPU, 1 GB | PostgreSQL/filesystem later | local auth boundary; metrics; metadata backup |
| SGAI-CLD01 | optional remote Linux practice | Ubuntu VM if verified free | Optional edge | provider-dependent | verified offer, SSH, WireGuard | firewall, keys, updates; offsite test only |
| SGAI-K8S01 | k3s learning lab | WSL2/container or later VM | Orchestration | 2 vCPU, 2–4 GB | Docker/WSL or VM | isolated cluster; metrics; manifest/config backup |

## Logical roles (not servers)

The inventory has **11 logical servers and 2 logical roles** (ADR-P21-008, approved 2026-11-16). The roles have no address, DNS record or resource budget of their own; both are currently executed from SGAI-LNX01's WSL2 Ubuntu.

| Role | Function | Hosted on | Source |
|---|---|---|---|
| SGAI-SEC01 | security management and documentation (repository-based; not a deployed SOC) | SGAI-LNX01 (WSL2) | `architecture/security-architecture.md` |
| SGAI-AUTO01 | automation control node (Ansible, PowerShell, Bash/Python audits) | SGAI-LNX01 (WSL2) | `architecture/automation-architecture.md` |

No identity may be treated as running until its deployment record, health check and backup decision are documented.
