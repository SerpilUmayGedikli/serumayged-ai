# Firewall Policy — DENY BY DEFAULT

| Rule ID | Source | Destination | Protocol | Port | Action | Direction | Business justification | Logging |
|---|---|---|---|---|---|---|---|---|
|FW-001|Corporate LAN|DMZ|TCP|443|ALLOW|intra|Internal web access|allow|
|FW-002|Management|Server Network|TCP|22,3389|ALLOW|intra|Authorized administration|allow|
|FW-003|AI & Research|Database|TCP|5432|ALLOW|intra|Approved data access|allow|
|FW-004|Backup|Server Network|TCP|22,443|ALLOW|intra|Backup jobs|allow|
|FW-005|Management|Server Network|UDP/TCP|53|ALLOW|intra|DNS administration/use|allow|
|FW-999|ANY|ANY|ANY|ANY|DENY|any|Default deny|deny|

HTTPS is only Corporate→DMZ unless an approved exception exists. SSH/RDP only Management→approved Servers; PostgreSQL only approved AI/app sources→Database; DNS only designated clients→internal DNS. Monitoring requires a future explicit rule to monitored service ports, not blanket access. Rules are design data only and are not applied to any firewall.

Notes (Phase 21.9 decisions, approved 2026-11-16):

- **FW-003** source *AI & Research* means VLAN 40 **research clients**. SGAI-AI01 (`10.30.20.13`) and SGAI-MLO01 (`10.30.20.14`) are servers in the Server Network (VLAN 20) and are not covered by FW-003 (ADR-P21-005).
- **FW-004:** TCP 8007 (Proxmox Backup Server) was removed from the default rule; it applies only if PBS is ever chosen (ADR-P21-002). Restic is the single primary candidate. The direction of FW-004 was unresolved until 2026-12-01 (it is written Backup -> Server, i.e. pull, while the database diagram implies the database side initiating, and the destination covers only Server VLAN 20). `ADR-P21-010` was `APPROVED` by the owner on 2026-12-01: no cross-zone backup rule while all servers share one laptop; once SGAI-BKP01 is a separate host, FW-004 is to be rewritten as push rules `<source zone> -> Backup VLAN 80` (SFTP 22 or HTTPS 443 depending on the repository backend). The rule text above is kept until that rewrite and is not an active rule.

## Planned flows (PLANNED - not active rules, not in `network-plan.json`)

Narrowest model: one source host, one destination host, one port, stateful and logged; default deny (FW-999) stays. Ids carry a `P-` prefix so they cannot be mistaken for real rules (ADR-P21-006).

| Id | Source zone / server | Destination zone / server | Protocol / port | Business reason | Compose support today | Status |
|---|---|---|---|---|---|---|
| P-AI-DB | Server VLAN 20 / SGAI-AI01 `10.30.20.13` | Database VLAN 50 / SGAI-DB01 `10.30.50.10` | TCP 5432 | AI metadata only | none (DB alone on the internal `sgai_db_net`) | PLANNED |
| P-MLO-DB | Server VLAN 20 / SGAI-MLO01 `10.30.20.14` | Database VLAN 50 / SGAI-DB01 | TCP 5432 | MLflow backend store (optional: a filesystem backend needs no flow) | none (no MLflow service) | PLANNED, optional |
| P-MON-DB | Server VLAN 20 / SGAI-MON01 `10.30.20.12` | Database VLAN 50 / SGAI-DB01 | TCP 9187 (exporter next to PostgreSQL), not 5432 | Prometheus scrapes the exporter; the monitoring host gets no database access | none (no exporter; `sgai_mon_net` and `sgai_db_net` are separate, both internal) | PLANNED |
| P-CORP-DC | Corporate VLAN 10 (named clients only) / endpoints | Server VLAN 20 / SGAI-DC01 `10.30.20.10` | step 1: DNS 53 TCP/UDP; Kerberos 88, kpasswd 464, LDAP 389 (LDAPS 636), SMB 445, RPC 135 only when real domain-joined clients exist; no wide dynamic RPC range | name resolution and later authentication for corporate endpoints | none (no VM, no hypervisor) | PLANNED |
