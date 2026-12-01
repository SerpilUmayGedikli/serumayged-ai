# Architecture Decision Register (Phase 21.9)

**Date:** 2026-11-09 (approvals 2026-11-16; reviewed Phase 21.10) · **Status: ADR-P21-001 ... 009 are `APPROVED` by the owner (one by one, 2026-11-16) and applied (section 12); ADR-P21-010 and ADR-P21-011 were `NEEDS_USER_APPROVAL` until 2026-12-01 and are now `APPROVED` by the owner (sections 13 and 14; the decision is recorded, nothing was installed or deployed).** An approval records the decision; the affected files were changed in a separate step on 2026-11-16 (section 12).
**Scope:** options and recommendations for the nine open architecture questions found by the Phase 21.8 audit (`docs/testing/phase-21.8-consistency-privacy-audit.md`, findings F1-F12). No file other than this register, the public-release plan and the CI plan was created or changed; no configuration, source code, DNS, hosts file, firewall or service was touched.

## 0. How to read this register

- **ID scheme (settled in Phase 21.10).** `ADR-P21-nnn`: ADR, phase scope `P21`, sequential number; the standard, the status labels and the index are in `README.md` of this directory. The two legacy records `ADR-006` and `ADR-007` keep their ids (no renaming; ADR-001 to ADR-005 were never written). This register holds `ADR-P21-001` ... `ADR-P21-011`.
- **Location.** The repository keeps architecture documents in `architecture/`, and its only existing ADRs in `architecture/architecture-decisions/`; this register follows that structure instead of creating a second `docs/architecture/` tree.
- **Constraints inherited from accepted decisions.** ADR-006 (zero budget: no paid software, hardware or cloud) and ADR-007 (small workloads, sequential heavy profiles on this hardware). Every recommendation below is tested against them.
- **Evidence.** File references are to the committed repository. Statements about third-party tools reflect general upstream documentation and are marked *(unverified here)* where this repository could not test them; no tool was installed or run.
- **Host facts** (read-only, measured 2026-11-09, not re-measured in this phase): Windows 11 Home, 16 GiB RAM, 768 MiB available at measurement time, ~7.6 GiB Docker budget, 4 GB VRAM, Docker Desktop engine not running.
- **Status vocabulary.** `PROPOSED`, `NEEDS_USER_APPROVAL`, `APPROVED`, `REJECTED`, `SUPERSEDED` (decision states, see `README.md`); `PLANNED` (a rule/record that would exist after approval; it is **not** active anywhere); `NOT_DEFINED`. A record is `APPROVED` only when this file contains the owner's explicit approval with a date.

## 1. Summary table

| ID | Question | Recommendation | Status |
|---|---|---|---|
| ADR-P21-001 | BKP01 address | Assign `10.30.80.10` to SGAI-BKP01 (plan-level check found no conflict); add a PLANNED DNS record; real-network collision check before use | **APPROVED 2026-11-16** (applied 2026-11-16) |
| ADR-P21-002 | Backup tool | Restic as the single primary candidate; Borg only as a documented alternative; PBS only if a separate Proxmox host is ever chosen; port 8007 conditional on PBS | **APPROVED 2026-11-16** (applied 2026-11-16) |
| ADR-P21-003 | K8S01 profile | 2 vCPU / 2-4 GiB planning profile (single node, run alone); the 4 vCPU / 8 GiB value is not feasible on this host | **APPROVED 2026-11-16** (applied 2026-11-16) |
| ADR-P21-004 | Hypervisor | Do not select now; if a VM is ever needed, evaluate VirtualBox first; Proxmox only on separate hardware; Hyper-V is not available on Home | **APPROVED 2026-11-16** (applied 2026-11-16) |
| ADR-P21-005 | AI01/MLO01 zone | Keep both in Server VLAN 20 (current central plan); treat VLAN 40 as research *clients* only; list flows as PLANNED | **APPROVED 2026-11-16** (applied 2026-11-16) |
| ADR-P21-006 | Missing firewall flows | Four narrow PLANNED flows (AI01->DB01, MLO01->DB01, MON01->DB01 via exporter, Corporate->DC01 starting with DNS only); none is an active rule | **APPROVED 2026-11-16** (applied 2026-11-16) |
| ADR-P21-007 | DB access vs Compose | WEB01 is not a DB client; container clients via a dedicated internal data network; host-run clients only via loopback-only publication, each with approval | **APPROVED 2026-11-16** (applied 2026-11-16) |
| ADR-P21-008 | SEC01 / AUTO01 | Logical roles hosted on SGAI-LNX01 (WSL2), not additional servers: "11 logical servers + 2 logical roles" | **APPROVED 2026-11-16** (applied 2026-11-16) |
| ADR-P21-009 | Nginx DNS names | Keep the separate concepts; plan one CNAME `web` -> `sgai-web01`; no DNS for `health`, `app`, `api` | **APPROVED 2026-11-16** (applied 2026-11-16) |
| ADR-P21-010 | Backup flow direction (FW-004) | Option C now (no cross-zone backup rule while everything runs on one laptop), option B (push from each source zone to BKP01) when a separate backup host exists; pull (A) is not extended | **APPROVED 2026-12-01** |
| ADR-P21-011 | Restic adoption prerequisites | Adoption *planning* approved: repository on a user-provided external drive; repository password in a password manager plus an offline copy; installation and the restore test still need separate approval | **APPROVED 2026-12-01** |
| ADR-P21-012 | SGAI-MON01 logging pipeline (Alloy agent, Loki access through Grafana only) | Log agent Grafana Alloy `v1.22.0` self-logs only; Loki internal; Grafana the only host port (`127.0.0.1:3000`); no Docker socket; Promtail not used | **APPROVED 2026-11-18** |
| ADR-P21-013 | Agent-assisted infrastructure ontology (RDF/SHACL, deterministic agents) | Schema, SHACL rules and competency queries in `architecture/ontology/`; extraction is deterministic stdlib code with no LLM; the two SHACL findings are recorded as a baseline; no runtime or deployment effect | NEEDS_USER_APPROVAL |

## 2. ADR-P21-001 - SGAI-BKP01 IP address

**Current state.**
- Backup zone `10.30.80.0/24`, gateway `10.30.80.1`, VLAN 80, **no DHCP pool** (static only) (`architecture/ip-addressing-plan.md`, `vlan-design.md`, `network/config/network-plan.json`).
- `network-plan.json` lists `10.30.80.10` as the zone's only static address but does not name a host; no DNS record uses it.
- `architecture/backup-architecture.md` states BKP01 IP and DNS are `NOT_DEFINED`; `backup/tools/validate_backup_plan.py` *requires* that literal text; the portal also says "IP/DNS NOT_DEFINED". The only firewall rule naming the Backup zone is FW-004.

**Evidence checked (plan level, this phase).** `10.30.80.10` is inside the /24; it is not the gateway, network or broadcast address; it is not in a DHCP pool (there is none); no other zone, DNS record or document uses it; it is the only address in `10.30.80.0/24` besides the gateway. The convention "first static host is `.10`" is already used by SGAI-DC01 (`10.30.20.10`), SGAI-DB01 (`10.30.50.10`) and SGAI-WEB01 (`10.30.60.10`).
**Not proven:** absence of conflict on any *real* network. The whole `10.30.0.0/16` space is fictional and every document requires a collision check before real use.

| Alternative | Description | Consequences |
|---|---|---|
| A (recommended) | Assign `10.30.80.10` to SGAI-BKP01 and add `sgai-bkp01.ad.serumayged.test` as a PLANNED record | Resolves the contradiction in the direction the plan JSON already points; follows the zone convention; requires editing `backup-architecture.md` + its validator (which currently demands `NOT_DEFINED`), `network-plan.json`, `dns-design.md`, the portal text and the readiness matrix |
| B | Remove `10.30.80.10` from `network-plan.json` until a backup design exists | Keeps `NOT_DEFINED` truthful; loses the reservation; the plan then has a Backup zone with no host |
| C | Keep it as "reserved, unassigned" and say so in `backup-architecture.md` | Smallest change; leaves the identity without an address |

**Technical rationale.** The JSON is described as the canonical, testable plan; a reserved address with no owner is an inconsistency, and A removes it with the least invention. **Resources:** none. **Security impact:** neutral; it only names an address. A static address is required anyway because the zone has no DHCP. **Project impact:** about five small, mechanical edits and one validator update; no deployment impact (BKP01 stays `BLOCKED_DEPENDENCY`).
**Decision: APPROVED by the owner on 2026-11-16 - alternative A**, with the real-network collision check kept as an explicit precondition. Applied 2026-11-16: update `backup-architecture.md` and `validate_backup_plan.py` together (the validator currently requires the text `NOT_DEFINED`), `network-plan.json` + `dns-design.md` (PLANNED record), the portal text and the readiness matrix, then re-run the tests.

## 3. ADR-P21-002 - Backup tool

**Current state.** Four statements disagree: `backup/README.md` "Restic is the primary future candidate"; `architecture/server-inventory.md` "PBS or Linux"; `architecture/technology-stack.md` "Restic/Borg"; `docs/project/project-status.md` "pg_dump, Restic/Borg, PBS/ZFS/NFS". `network-plan.json` FW-004 (`Backup -> Server`, TCP 22, 443, 8007) contains 8007, the port of the Proxmox Backup Server web/API service *(unverified here)*. `pg_dump`/`pg_restore` for PostgreSQL are consistently described and are not alternatives to a file-level tool. Nothing is installed; no backup or restore has ever run. The single 1 TB SSD does not meet 3-2-1 (`backup-architecture.md`).

| Alternative | Fit for this project *(upstream properties, unverified here)* | Resources | Security |
|---|---|---|---|
| Restic | single binary; Windows and Linux; deduplicating; always-encrypted repositories; many backends (local, SFTP, S3-compatible); fits a Windows 11 + WSL2 host | modest CPU/RAM during a run; grows with repository size; not measured | encryption is built in; key management is `NOT_DEFINED` and must be solved first |
| BorgBackup | strong deduplication and compression; Linux/macOS native, Windows only through WSL | similar order of magnitude; not measured | encryption optional per repository; needs SSH-based remote or local repo |
| Proxmox Backup Server | VM/CT-oriented, needs its own host or VM and storage; web/API on 8007 | highest: a dedicated server footprint | strong features, but only meaningful with a Proxmox host |

**Technical rationale.** No Proxmox host exists or is planned (ADR-P21-004), so PBS has nothing to protect; Borg and Restic overlap, and listing both as required tools doubles the learning/maintenance surface for a one-person lab. Restic is the only candidate that is natively usable on the Windows side.
**Direction of flows (to verify when the tool is chosen).** FW-004 is written `Backup -> Server`. PBS and Restic-over-SFTP are normally **client-initiated** (the protected server connects to the backup target), which would be `Server -> Backup`; only a pull design (BKP01 logging in to servers over SSH) matches FW-004. The rule should be rewritten after the tool *and* the push/pull model are fixed.
**Proposed decision.** Restic is the single primary candidate for file-level and `pg_dump` artefact backups; Borg is recorded as "evaluated alternative, not required"; PBS is considered only if a separate Proxmox host is decided; TCP 8007 is documented as **conditional on PBS** and removed from the default rule; docs stop listing Restic and Borg together as the tool set.
**Resources:** none now (nothing installed). **Impact:** documentation consistency (4 files) and a firewall-rule rewrite later. **Decision: APPROVED by the owner on 2026-11-16 - Restic as the single primary candidate.** The wording "candidate" is kept: installing and testing Restic is still a separate, approved step. Applied 2026-11-16: align the four documents (stop listing Restic and Borg together), mark TCP 8007 as PBS-only, and rewrite FW-004 after the push/pull model is fixed.

## 4. ADR-P21-003 - SGAI-K8S01 resource profile

**Current state.** `virtualization/vm-inventory/logical-vms.yaml`: 4 vCPU / 8192 MiB / 60 GiB. `architecture/server-inventory.md` and `kubernetes-architecture.md`: 2 vCPU / 2-4 GB. `kubernetes/resource-quota.yaml` (namespace `apps`): requests 2 vCPU / 2 GiB, limits 4 vCPU / 4 GiB, 10 pods. Docker budget is about 7.6 GiB for everything; policy is one heavy profile at a time (ADR-007, `resource-allocation.md`). No cluster tool is installed or chosen (k3s, kind, k3d, Minikube, kubeadm are only compared).

| Alternative | Consequences |
|---|---|
| A (recommended) 2 vCPU / 2-4 GiB, single node, nothing else heavy running | Matches four of five documents; leaves room for Windows; still not proven to fit |
| B 4 vCPU / 8 GiB / 60 GiB | Exceeds the ~7.6 GiB Docker budget and most of a 16 GiB host; would block every other profile and risks host instability |
| C Defer any figure until a tool is chosen | Honest but keeps the contradiction in the repository |

**Rationale and caveats.** A is a *planning profile for future lab experiments only*; no statement is made that the host has enough resources for a real cluster (available RAM was 768 MiB at the last measurement). The namespace quota's 4 GiB *limit* is a ceiling for one namespace, not a reservation, and together with Kubernetes system components it does not fit a 4 GiB node: treat it as a guard, not as a sizing. No deployment decision may be taken without a fresh measurement. **Security:** no change. **Impact:** one YAML file would be edited later (`logical-vms.yaml`); `NOT_RUN`/`BLOCKED_RESOURCE_LIMIT` status is unchanged. **Decision: APPROVED by the owner on 2026-11-16 - alternative A (2 vCPU / 2-4 GiB planning profile, single node, run alone, plan only).** Applied 2026-11-16: update `virtualization/vm-inventory/logical-vms.yaml`; no claim that the host can run a cluster.

## 5. ADR-P21-004 - Hypervisor

**Current state.** `virtualization-architecture.md` lists "separate VM host: Proxmox VE or Hyper-V", "portable test: QEMU/KVM or VirtualBox", VMware ESXi as reference only, and says "WSL2 is not a VM host" and "Proxmox is never installed inside WSL2". The host is **Windows 11 Home**, where the Hyper-V host role is not offered (Microsoft edition documentation; not tested on this machine; upgrading to Pro is a paid change and conflicts with ADR-006). VM-based identities: SGAI-DC01 (3-4 GB), SGAI-NET01 (1-2 GB), optionally K8S01/CLD01.

| Option | Works on this host? | Resources and trade-offs *(general upstream knowledge, unverified here)* | Security/isolation |
|---|---|---|---|
| VirtualBox | Yes on Windows Home; can coexist with WSL2/Docker Desktop through the Windows hypervisor platform, usually with a performance penalty | free; each VM consumes its configured RAM on top of Docker's budget | good isolation; host-only/internal networks fit the VLAN lab |
| QEMU/KVM | KVM acceleration is Linux-only; on Windows QEMU uses other accelerators or slow emulation; inside WSL2 nested virtualization is not assumed | free; more manual work | flexible, but more complex to secure |
| Hyper-V | **Not available on Home** | - | - |
| Proxmox VE | Not on this host: it is a bare-metal installer needing its own machine/disk; never inside WSL2; running it nested in another hypervisor is heavy | needs separate hardware | a proper lab hypervisor, but outside the current hardware |

**Proposed decision.** Do **not** select a hypervisor in this phase; no phase currently needs one. If a VM is ever required (most likely SGAI-DC01), evaluate VirtualBox first after a fresh resource measurement; treat Proxmox VE as valid only with separate hardware; keep QEMU as an advanced alternative; do not present WSL2 as a general VM host. GPU passthrough remains `NOT_IMPLEMENTED` (laptop GPU, 4 GB VRAM). **Resources:** a DC VM plus the Docker budget cannot run together on 16 GiB. **Decision: APPROVED by the owner on 2026-11-16 as proposed - no hypervisor is selected now**; VirtualBox is the first option to evaluate if a VM is ever needed (after a fresh resource measurement), Proxmox VE only with separate hardware, QEMU as an advanced alternative, Hyper-V unavailable on Home; WSL2 is never presented as a general VM host. Applied 2026-11-16: reword the "separate VM host" row in `virtualization-architecture.md` and `technology-stack.md`.

## 6. ADR-P21-005 - AI01 / MLO01 network zone

**Current state (central plan).** `network-plan.json` lists SGAI-AI01 `10.30.20.13` and SGAI-MLO01 `10.30.20.14` as static addresses in the **Server Network (VLAN 20)** with DNS records; `network-architecture.md` lists both under "Server Network". VLAN 40 "AI & Research" (`10.30.40.0/24`) has only a DHCP pool (`.100-.149`) and is described as "approved research clients". `server-inventory.md` writes zone "AI compute" / "AI/MLOps" (logical resource groups, not VLANs). FW-003 uses *AI & Research* as the source toward the database.

| Alternative | Consequences |
|---|---|
| A (recommended) Keep AI01/MLO01 in VLAN 20; VLAN 40 = research clients; clarify wording | No address/DNS/JSON/validator changes; separates "servers" from "clients" |
| B Move AI01/MLO01 to VLAN 40 | Changes two IPs, DNS, JSON and validators; mixes server and client roles in one DHCP-oriented zone |
| C Split (AI01 in VLAN 40, MLO01 in VLAN 20) | Two placement rules for one platform; more rules |

**Decision: APPROVED by the owner on 2026-11-16 - alternative A (AI01/MLO01 stay in Server VLAN 20; VLAN 40 means research clients).** Applied 2026-11-16: clarify the wording in `server-inventory.md` and the firewall documents; no address, DNS, JSON or validator change. **PLANNED flows** (none is an active firewall rule; the existing rule set is unchanged):

| # | From -> to | Purpose | Status |
|---|---|---|---|
| 1 | research clients (VLAN 40) -> MLO01 UI | view experiments (via reverse proxy, Management/VPN only per `reverse-proxy-design.md`) | PLANNED |
| 2 | research clients (VLAN 40) -> AI01 inference API | call the model service (authenticated) | PLANNED |
| 3 | AI01 (.13) -> MLO01 (.14) | log runs/artefacts to the tracking server | PLANNED |
| 4 | AI01 (.13) -> DB01 (.10) TCP 5432 | metadata only | see ADR-P21-006 |
| 5 | MLO01 (.14) -> DB01 (.10) TCP 5432 | tracking backend (or filesystem backend, no flow) | see ADR-P21-006 |
| 6 | MON01 (.12) -> AI01/MLO01 | metrics scraping (exporter/endpoint does not exist) | PLANNED, not an active scrape target |

FW-003 (VLAN 40 -> DB 5432) stays as the research-client path and should not be read as covering AI01/MLO01. **Resources/security:** none/neutral; clarifies least privilege. **Owner approval required: yes.**

## 7. ADR-P21-006 - Missing firewall flows

All four flows are **PLANNED**, not active. Addresses come from `network-plan.json` (fictional). The narrowest model is: one source host (/32) -> one destination host (/32) -> one port, stateful, logged, default deny retained (`FW-999`). Proposed IDs are placeholders (`P-` prefix) so they cannot be mistaken for entries in the real rule set.

| Proposed | Source zone / server | Destination zone / server | Protocol / port | Business reason | Compose support today | Status |
|---|---|---|---|---|---|---|
| P-AI-DB | Server VLAN 20 / SGAI-AI01 `10.30.20.13` | Database VLAN 50 / SGAI-DB01 `10.30.50.10` | TCP 5432 | AI metadata (`database-architecture.md`: "metadata only") | None: PostgreSQL sits alone on the `internal` network `sgai_db_net`; AI01 would be a host-side Python process | PLANNED |
| P-MLO-DB | Server VLAN 20 / SGAI-MLO01 `10.30.20.14` | Database VLAN 50 / SGAI-DB01 | TCP 5432 | MLflow backend store; a filesystem backend (`server-inventory.md`: "PostgreSQL/filesystem later") would need no flow at all | None: no MLflow service exists (`mlops/` is empty) | PLANNED, optional |
| P-MON-DB | Server VLAN 20 / SGAI-MON01 `10.30.20.12` | Database VLAN 50 / SGAI-DB01 | TCP 9187 (PostgreSQL exporter) rather than 5432 | Prometheus scrapes an exporter that runs next to PostgreSQL (the exporter talks to the database locally); avoids giving the monitoring host database access | None: no exporter service; `sgai_mon_net` and `sgai_db_net` are separate and both `internal` | PLANNED |
| P-CORP-DC | Corporate VLAN 10 (named clients only) | Server VLAN 20 / SGAI-DC01 `10.30.20.10` | Step 1: DNS 53 TCP/UDP. Only when real domain-joined clients exist: Kerberos 88, kpasswd 464, LDAP 389 (LDAPS 636 optional), SMB 445 (SYSVOL/GPO), RPC 135 plus its dynamic range *(standard AD port set, from general documentation; verify in a design review)* | Name resolution and, later, authentication for corporate endpoints; the architecture table already says Corporate needs "approved DNS" | None: the DC is a VM-based identity; no hypervisor, no VM (ADR-P21-004) | PLANNED |

Notes: (1) `database-network-security.md` already marks MON01 -> DB01 as "future explicit rule" and calls the AI/app source "planned least-privilege allow". (2) Broad ranges (for example the whole dynamic RPC range, or whole-VLAN sources) are deliberately **not** proposed. (3) Only FW-005 (Management -> Server, DNS) exists today. (4) FW-004's direction question is in ADR-P21-002. **Resources:** none. **Security:** each added flow is an attack-surface increase; each should be added only with its service. **Decision: APPROVED by the owner on 2026-11-16 - all four flows as narrow PLANNED entries** (P-AI-DB, P-MLO-DB optional, P-MON-DB via exporter 9187, P-CORP-DC starting with DNS only; no wide RPC range). They are documentation entries only: no active firewall rule and no change to `network-plan.json` is made by this decision. Applied 2026-11-16: record them as PLANNED in the firewall documents with the `P-` ids.

## 8. ADR-P21-007 - WEB / AI / MLO to database access versus the Compose design

**Documents vs reality.**
- `database-architecture.md` draws `SGAI-WEB01 application layer -->|approved SQL| DB`, AI01 "metadata only", MLO01 "experiment metadata", MON01 "read-only metrics".
- `database-network-security.md` says WEB01/Nginx -> DB is **denied, never proxied**.
- Compose: one PostgreSQL service on `sgai_db_net` (`internal: true`, single member, no published port, alias `sgai-db01`). There is no application, MLflow or exporter service, so **no client can connect at all**; a client in another Compose project cannot see an `internal` network it is not attached to.
- WEB01 is an Nginx reverse proxy; its `app`/`api` virtual hosts return 503 (no backend). Any component that talks SQL would be a future application/API backend, not Nginx.

| Alternative | How it works | Trade-offs |
|---|---|---|
| A Join the database network | Client services (same or another Compose project) attach to `sgai_db_net` (requires declaring it `external` for other projects; `docker/compose/README.md` forbids external networks unless an integration is approved and documented) | no host port; membership gives network reach to PostgreSQL (authentication still applies); couples project lifecycles |
| B Dedicated shared data network (recommended for containers) | a small internal network (for example `sgai_data_net`) that only PostgreSQL and approved container clients join | explicit and reviewable; one more named network; per-port filtering is not available inside Docker, so least privilege comes from membership + `pg_hba`/roles |
| C Loopback publication for host-run clients | needed for AI01 when it runs as Python on the host/WSL; DB needs a non-internal path and `127.0.0.1:5432` publication | opens a host port (loopback only; never `0.0.0.0`); any local process can try to connect; needs password + role restrictions |
| D Admin-only access | `docker exec`/temporary shell for maintenance | no application access; fine for administration |

**Proposed decision.** WEB01 is removed from the list of DB clients (documentation fix, later); containerised clients use B; the host-run AI01 demo uses C only if and when a database path is actually needed, each time with explicit approval; the Compose files stay unchanged in this phase. **Resources:** negligible. **Security:** B and C both depend on the database role design (`database/security/*`) and a restrictive `pg_hba`, which are not yet applied. **Decision: APPROVED by the owner on 2026-11-16 - alternative B for containerised clients; WEB01 is not a DB client; host-run AI01 only via loopback-only publication and only with a separate approval each time.** The Compose files are not changed by this decision. Applied 2026-11-16: fix the WEB01 -> DB arrow in `database-architecture.md`; a future `sgai_data_net` needs its own approved integration document before any `external` network is declared.

## 9. ADR-P21-008 - SEC01 and AUTO01

**Evidence.** `security-architecture.md`: SGAI-SEC01 is "a logical WSL2/repository security-management identity, not a running server"; `security-operations-center.md`: "not a live SOC". `automation-architecture.md`: SGAI-AUTO01 is "a logical control-node identity, initially WSL2 Ubuntu, not a deployed server". `final-enterprise-architecture.md` mentions SEC01 but not AUTO01; neither is in `server-inventory.md`; both are absent from the network plan and DNS. SGAI-LNX01 is "Linux administration; WSL2/container host" - the same WSL2 Ubuntu environment.

| Alternative | Consequences |
|---|---|
| A (recommended) Logical **roles** hosted on SGAI-LNX01 (WSL2) | Keeps "11 logical servers"; adds a small "logical roles" table; no new address, DNS or resource entry |
| B Add as 12th and 13th servers | Requires addresses, DNS, resource budgets for things that are not servers; contradicts the documents' own wording |
| C Leave as is | The count and the inventory stay ambiguous |

**Decision: APPROVED by the owner on 2026-11-16 - alternative A (logical roles).** Applied 2026-11-16: add the roles table to the inventory. Wording to adopt: "The inventory has 11 logical servers and 2 logical roles (SGAI-SEC01 security management/documentation; SGAI-AUTO01 automation control node), both currently executed from SGAI-LNX01's WSL2 Ubuntu." No new server is added; no evidence supports an independent one. **Resources/security:** none/neutral. **Owner approval required: yes** (inventory semantics).

## 10. ADR-P21-009 - Nginx names versus DNS design

**Concepts (kept separate).**

| Concept | Value today | Where defined |
|---|---|---|
| Logical server | SGAI-WEB01 | inventory |
| Planned internal DNS name | `sgai-web01.ad.serumayged.test` -> `10.30.60.10` (DMZ) | `network-plan.json`, `dns-design.md` |
| Docker service / container / network | `nginx` / `sgai-web-nginx` / `sgai_web_net` (no network alias) | `docker/compose/web/docker-compose.yml` |
| Published endpoint | `127.0.0.1:8088` -> container `8080` | same |
| Nginx virtual hosts (`server_name`) | `web.`, `app.`, `api.`, `health.` + `.ad.serumayged.test`; any other Host -> `default_server` -> `444` | `web/nginx/conf.d/*.conf` |
| Host header | what the client sends; selects the virtual host | `web/nginx/README.md` |
| Reverse-proxy upstreams | none (`app`/`api` return 503) | `web.conf` |

**Gaps.** DNS has no record for `web`, `app`, `api` or `health`; the plan's name (`sgai-web01...`) is not an Nginx `server_name`. `health.` exists only so the container healthcheck can send `Host: health.ad.serumayged.test` from inside the container (the Phase 21.5 H1 healthcheck fix): **it never needs a DNS record and should not get one**. `app`/`api` are 503 placeholders: a record would advertise endpoints that do not exist.

| Alternative | Consequences |
|---|---|
| A (recommended) Plan one CNAME `web.ad.serumayged.test` -> `sgai-web01.ad.serumayged.test`; no DNS for `app`, `api`, `health` until backends exist | Minimal, matches the Nginx config as designed |
| B Rename the Nginx `server_name` to `sgai-web01...` | Edits Nginx config, portal tests, healthcheck test and docs; loses the role-based names |
| C Create records for all four names | Advertises non-existent services |

**Proposed decision.** A; `PLANNED` only. No DNS or hosts file is changed by this register; for local use the documented `curl -H "Host: web.ad.serumayged.test" http://127.0.0.1:8088/` remains the only path, and any name mapping on the Windows host stays a separate approval. **Resources:** none. **Security:** keeps unknown Hosts rejected (`444`). **Decision: APPROVED by the owner on 2026-11-16 as proposed - alternative A**: plan only `web.ad.serumayged.test` -> CNAME `sgai-web01.ad.serumayged.test` (PLANNED); no DNS for `health`, `app`, `api`. Applied 2026-11-16: add the PLANNED record to the DNS documents; no DNS or hosts change is made.

## 11. Open items, numbering and next steps

**Approval log (owner, 2026-11-16, step by step):** 008 and 005; then 001, 002 and 003; then 006, 007, 004 and 009 - all nine approved as recommended. An approval fixes the decision; the follow-up file changes were applied afterwards (section 12).

1. Numbering scheme: **settled** in Phase 21.10 (`README.md`): scoped `ADR-<scope>-<nnn>`, legacy `ADR-006`/`ADR-007` kept unchanged.
   Open sub-items of approved decisions: (a) ADR-P21-001: the real-network collision check for `10.30.80.10` has **not** been done and nothing in this repository claims the address is free on any real network; whether to defer it until a real network or hypervisor exists (recommended) or to ask the owner to check the actual network earlier needs the owner's acknowledgement; (b) ADR-P21-002 follow-ups are the new ADR-P21-010 (flow direction) and ADR-P21-011 (Restic prerequisites).
2. Suggested implementation order: 008, 005 (wording) -> 001, 002, 003 (data and validators) -> 006, 007 (firewall/DB documents) -> 004, 009.
3. After approval, apply each accepted decision in its own reviewed change with its own test (for example a repository test that checks DNS, IP, VLAN and zone consistency; see `docs/project/ci-readiness-plan.md`).
4. Nothing in this register changes deployment status: every affected server keeps its gate (`BLOCKED_RESOURCE_LIMIT`, `BLOCKED_DEPENDENCY`, `NOT_READY`) and nothing is `DEPLOYED`.

## 12. Applied changes (2026-11-16)

Applied after the approvals, documentation/plan/validator/portal only; no Compose file, source code, DNS, hosts file, firewall or service was touched. Nothing is committed.

| ADR | Files changed |
|---|---|
| 001 | `architecture/backup-architecture.md`, `backup/tools/validate_backup_plan.py` (now requires `10.30.80.10` and `PLANNED` instead of `NOT_DEFINED`), `network/config/network-plan.json` (PLANNED `sgai-bkp01` A record), `architecture/dns-design.md`, `architecture/server-inventory.md`, `docs/project/project-status.md`, portal text (`web/nginx/html/index.html`) |
| 002 | `architecture/server-inventory.md`, `architecture/technology-stack.md`, `docs/project/project-status.md`, `architecture/backup-architecture.md`; TCP 8007 removed from FW-004 in `architecture/firewall-policy.md` and `network-plan.json` (documented as PBS-only); the rule's direction is still to be rewritten once the push/pull model is fixed |
| 003 | `virtualization/vm-inventory/logical-vms.yaml` (K8S01 now 2 vCPU / 4096 MiB upper bound, planning profile) |
| 004 | `architecture/virtualization-architecture.md` ("separate VM host" row: not selected) |
| 005 | `architecture/server-inventory.md`, `architecture/network-architecture.md`, `architecture/firewall-policy.md` (notes), `docs/project/project-status.md`, portal zone text |
| 006 | `architecture/firewall-policy.md` (planned flows P-AI-DB, P-MLO-DB, P-MON-DB, P-CORP-DC), `architecture/database-network-security.md`; not added to `network-plan.json` rules |
| 007 | `architecture/database-architecture.md` (WEB01 is not a DB client; client access model), `architecture/database-network-security.md`; Compose unchanged |
| 008 | `architecture/server-inventory.md` (logical roles table), `architecture/final-enterprise-architecture.md`, `docs/project/project-status.md` |
| 009 | `architecture/dns-design.md` (PLANNED CNAME `web`; no `health`/`app`/`api` records) |

Regression test: `tests/phase_21/test_architecture_decisions.py` (verified against 13 re-introduced inconsistencies). Still open: ADR numbering scheme; the real-network collision check for `10.30.80.10`; the push/pull model and direction of FW-004; installing and testing Restic.

## 13. ADR-P21-010 - Direction of the backup flow (FW-004)

**Status: APPROVED by the owner on 2026-12-01** (approval given in chat): option **C now, B later**. While every logical server runs on one laptop, no cross-zone backup rule is needed and FW-004 applies only once SGAI-BKP01 is a separate host; when that happens, each source zone pushes to the backup repository on BKP01 (option B, `<source zone> -> Backup VLAN 80`); the pull model (A) is not extended. Drafted in Phase 21.10 as NEEDS_USER_APPROVAL; the evidence and options below are kept as written. No firewall, network or configuration was applied: the rules remain design data.

**Evidence.**

| Source | What it says |
|---|---|
| `network/config/network-plan.json` and `architecture/firewall-policy.md` FW-004 | source **Backup Network**, destination **Server Network**, TCP 22 and 443, "Backup jobs": the backup zone initiates (pull) |
| `architecture/network-architecture.md` zone table | Backup zone "required access: approved backup flows **to servers**": also pull |
| `architecture/database-architecture.md` diagram | `DB --> SGAI-BKP01 planned backup`: the database side initiates (push) |
| FW-004 destination | only Server VLAN 20 (LNX01, DC01, MON01, AI01, MLO01); the database (VLAN 50) and web (VLAN 60) zones are not covered in either direction |
| Backup tool (ADR-P21-002) | Restic runs on the machine that is backed up and writes to a repository, i.e. it is client-initiated *(upstream design; not verified here)* |
| Reality of this lab | all logical servers run on one laptop; the VLANs are a fictional design and no real traffic crosses them, so the rule is design intent, not an enforced firewall |

The direction is therefore **not decided by the evidence**: two documents say pull, one says push, and the destination list is incomplete in both models.

| Alternative | Meaning | Trade-offs |
|---|---|---|
| A. Pull (as FW-004 reads today) | BKP01 logs in to every source (TCP 22 into the sources) | BKP01 concentrates access to all servers (a compromised backup host reaches everything); awkward for Restic, which does not pull; needs the destination list extended to VLAN 50 and others |
| B. Push | each source connects to the backup repository on BKP01 (SFTP 22 or HTTPS 443, depending on the repository backend); rules read `<source zone> -> Backup VLAN 80` | fits Restic; sources hold write-only credentials (with an append-only repository mode if used, *unverified here*); needs one planned rule per source zone and rewording of the zone table |
| C. No network rule for now | the repository stays on the same host (local or external disk) while everything is one laptop | no cross-zone rule is needed until a real separate backup host exists; FW-004 is then documented as "applies when BKP01 is a separate host" |

**Resources:** none. **Security:** B or C avoid a credential-concentrating backup host; A is the least favourable. **Recommendation (not a decision):** C now and B when a separate backup host is ever defined; do not extend A. **Owner approval required: yes.** Until then FW-004 is described as written (Backup -> Server, TCP 22/443) and flagged as unresolved in `architecture/firewall-policy.md`.

## 14. ADR-P21-011 - Restic adoption prerequisites

**Status: APPROVED by the owner on 2026-12-01** (approval given in chat) for adoption *planning*, with two prerequisites chosen: **repository target** = a user-provided external drive (not the project/Git disk; the drive is not yet available, so this row stays open in practice); **key management** = the repository password kept in a password manager plus an offline copy, never in Git, on the repository medium or in any tracked file. Not approved by this record: installing Restic on the host, scheduling, and the restore test; each needs its own approval. The Phase 21.28 DR drill used Restic inside a disposable lab container only (`DRILL_PASS`, lab evidence), which does not count as adoption. Drafted in Phase 21.10 as NEEDS_USER_APPROVAL; the original text follows unchanged.

Original text: ADR-P21-002 (approved) made Restic the single primary *candidate*; it is **not selected, not installed and has never run**. This record lists what must be settled before installation is even proposed. Nothing here is implemented.

| Prerequisite | Requirement | State |
|---|---|---|
| Disk space | space for the repository on a medium **other than** the project/Git location; the single 1 TB SSD does not meet 3-2-1 (`backup-architecture.md`); the size depends on what is backed up and must be estimated before choosing a target; last measured free disk was 143.7 GiB on 2026-11-09 (stale) | `NOT_DEFINED` |
| Repository target | options within the zero budget: a second internal/external drive (user-provided), or a local folder on the same disk (no protection against disk loss); cloud/S3 or a remote host would cost money or need a host that does not exist | `NOT_DEFINED` |
| Encryption key management | Restic repositories are always encrypted; losing the repository password makes the data unrecoverable; the password must be kept outside Git, outside the repository medium and outside any tracked `.env` or Compose file (for example in a password manager plus an offline copy); owner and recovery procedure must be named; rotation by adding/removing keys *(upstream feature)* | `NOT_DEFINED` |
| Scope | what is protected: configuration and documentation are already versioned in Git; the real candidates are `pg_dump` artefacts and local `.env` files (the latter only with care); datasets, model weights and logs are excluded by policy | `NOT_DEFINED` |
| Restore test | a documented restore into an empty, isolated directory, with `restic check` and a checksum comparison against the source, recorded as evidence; no restore over live data; RPO/RTO set before the test (`backup-retention-policy.md` marks several values `NOT_DEFINED until restore test`) | `NOT_RUN` |
| Flow direction | ADR-P21-010 | `APPROVED` 2026-12-01 (C now, B later) |
| Installation | a pinned release from the upstream project (Windows or WSL), verified signature, installed only with the owner's approval; no package manager action is taken by documentation work | not approved |
| Scheduling and resources | runs only while no other heavy profile is active (resource policy); CPU/RAM/IO use not measured | not measured |
| Retention | map the retention table (7 daily/4 weekly/3 monthly for PostgreSQL metadata, others `NOT_DEFINED`) to Restic forget/prune rules after the restore test | `NOT_DEFINED` |

**Recommendation:** approve Restic *adoption planning* only after the owner has chosen a repository medium and a key-custody method; keep "candidate" wording everywhere until the first successful, recorded restore test. **Owner approval required: yes** (adoption and each prerequisite).

## 15. ADR-P21-012 - SGAI-MON01 logging pipeline: Alloy, Loki access and Grafana edge

**Status: APPROVED by the owner on 2026-11-18** (approval given in chat, recorded in Phase 21.26). Drafted in Phase 21.24 as NEEDS_USER_APPROVAL. Approval records the decision only; the runtime checks in `docs/testing/phase-21.24-logging-pipeline-runtime.md` remain as they were recorded, and nothing has been deployed.

**Date:** 2026-11-18 · **Scope:** SGAI-MON01 (`docker/compose/monitoring/docker-compose.yml`, profile `logging`).

### 15.1 Context

- Phase 21.23 ran `grafana/loki:3.4.2` with the repository configuration. Loki started, the compactor ran and push/query worked, but the run was `RUNTIME_PARTIAL`: no host access path existed and nothing sent logs to Loki.
- Loki stays on the internal network `sgai_mon_net`, which has `internal: true`.
- The first architecture (Module 8) names "Promtail or compatible agents". Promtail reached end of life on 2 March 2026 (Grafana documentation, `https://grafana.com/docs/loki/latest/send-data/promtail/`); Grafana Alloy is the supported path.
- Host access is needed for the owner to view logs, through Grafana only.

### 15.2 Decision

| Component | Networks | Host port | Notes |
|---|---|---|---|
| `loki` | `sgai_mon_net` (internal) | none | readiness healthcheck inside the container, `start_period` 240 s |
| `alloy` | `sgai_mon_net` | none | pinned `grafana/alloy:v1.22.0`, uid 473, self-logs only |
| `grafana` | `sgai_mon_net` + `sgai_mon_edge` (not internal) | `127.0.0.1:3000:3000` | the only host-facing service; anonymous access off |

- **Log agent:** Grafana Alloy, sending its own logs to Loki (`logging { write_to }` → `loki.write`). Labels `job="sgai_alloy"` and `host="SGAI-MON01"`.
- **Forbidden in Phase 21.24:** Docker socket mounts, `discovery.docker`, `loki.source.docker`, host log mounts, file sources. A future Nginx file source for SGAI-WEB01 is documented only (phase document section 4).
- **Datasource:** Loki provisioned by file (`uid: sgai-loki`, `url: http://loki:3100`, not default; Prometheus remains the default).

### 15.3 Options considered and rejected

1. **Publish Loki on the host** (`127.0.0.1:3100`). Rejected: it exposes the log store and its unauthenticated push API to host processes. Access is through Grafana instead.
2. **Remove `internal: true` from `sgai_mon_net`.** Rejected: it would give Prometheus, Alloy and Loki an outbound route; only Grafana needs one.
3. **Promtail.** Rejected: end of life since 2 March 2026.
4. **Docker socket with container log discovery.** Rejected: mounting the socket gives a container root-equivalent control of the Docker engine that is shared with the Supabase/fitlog projects. Discovery was not needed for the first pipeline.

### 15.4 Consequences and risks

- Grafana gains an outbound-capable network (`sgai_mon_edge`). Mitigation: no other service joins it; anonymous access is off; the admin password is required from the environment.
- A host-facing Grafana port exists only when the `logging` or `minimal` profile is started deliberately.
- Alloy is the only log agent in this design; Nginx and PostgreSQL logs are not collected yet (planned).
- Loki startup takes about three minutes (Phase 21.23 observation); the healthcheck `start_period` is 240 s, and Alloy and Grafana wait for `service_healthy`. Grafana's wait is `required: false` so that profile `minimal` alone still starts.
- The Alloy configuration is validated only by a bounded static parser in the test and by `alloy fmt`/`run` if a runtime phase is approved. Neither has run.

### 15.5 Implementation status (static only)

- `monitoring/config/alloy/config.alloy`, `monitoring/provisioning/datasources/loki.yml`, the compose changes, a `sgai-monitoring-logging` registry entry, `tests/phase_21/test_logging_pipeline_config.py`.
- Loki configuration `monitoring/config/loki.yml` was not changed.

### 15.6 Owner decision required

Approve, amend or reject this ADR. Until then the logging services stay `DESIGNED`/`STATICALLY_VALIDATED`, and no deployment or runtime claim depends on it.

## 16. ADR-P21-013 - Agent-assisted infrastructure ontology (RDF/SHACL, deterministic agents)

**Status: NEEDS_USER_APPROVAL.** Drafted in Phase 21.27. No owner approval exists; the schema is not in force until the owner approves this record.

**Date:** 2026-11-18 · **Scope:** `architecture/ontology/` (schema, six SHACL shapes, six competency queries, three agents, generated graph, known findings) and `tests/phase_21/test_ontology.py`.

### 16.1 Context

- The repository holds the lab's architecture as many documents and Compose files. Questions such as "which services publish host ports" were answered by reading files by hand.
- The status audit (Phase 21.26 request) needed a repeatable answer. A machine-checked graph is one way to give it.

### 16.2 Decision

- Extraction (`agents/extract.py`) is deterministic: it reads four tracked sources only (Compose files, `operations/phase-21/service-registry.json`, the first table of `architecture/server-inventory.md`, the summary table of this register), uses only the standard library, calls no LLM and no network, and writes sorted N-Triples.
- Validation (`agents/validate.py`) applies six SHACL node shapes with pySHACL. The violation set is compared with `known-findings.json`; a difference fails.
- Competency questions (`agents/query.py`, `queries/cq01`–`cq06`) run SPARQL over the same graph.
- The schema changes only through an ADR. A service's host is taken only from the service registry; where the registry does not name a Compose service, no `hostedOn` triple is written and the gap is recorded as a finding.
- The rdflib and pyshacl packages are installed only in a virtual environment outside the repository.

### 16.3 Options rejected

- LLM-based extraction: rejected. Output would not be reproducible and could invent facts.
- A graph database service: rejected. It would need a container, memory and a port; the zero-budget and one-engine rules forbid it for this scope.
- Adding PyYAML: rejected. The package list is limited to rdflib and pyshacl; the extractor carries a small YAML subset reader instead.

### 16.4 Consequences and risks

- The Markdown table and the Compose subset are parsed by fixed rules; a format change can make rows be skipped. Skipped rows are printed on stderr and are not guessed.
- Blocked findings are recorded, not fixed by editing data or rules: `postgres` and `prometheus` have no `hostedOn` because the registry does not name them.
- The graph does not model runtime state or verification labels. A green SHACL result says nothing about deployment.

### 16.5 Implementation status (static only)

- Schema, shapes, queries, agents, generated N-Triples and `known-findings.json` are in `architecture/ontology/`; `tests/phase_21/test_ontology.py` runs them; no container, network or service was started.

### 16.6 Owner decision required

Approve, amend or reject this ADR. Until approval, the ontology is a repository artefact only and no document may cite it as evidence of deployment.
