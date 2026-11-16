# Database Network Isolation

SGAI-DB01 belongs to Database VLAN 50, subnet `10.30.50.0/24`, gateway `10.30.50.1`; PostgreSQL is planned at `10.30.50.10:5432`. It has no public or DMZ exposure and no host-published Compose port. A future `sgai_db_net` is internal Docker isolation, not an existing network.

| Source | Destination | Port | Decision |
|---|---|---:|---|
| Approved AI Research clients (VLAN 40, FW-003) | SGAI-DB01 | TCP 5432 | planned least-privilege allow |
| SGAI-AI01 / SGAI-MLO01 (Server VLAN 20) | SGAI-DB01 | TCP 5432 | PLANNED flows P-AI-DB, P-MLO-DB (`architecture/firewall-policy.md`); not active rules |
| Management Network | SGAI-DB01 | TCP 5432 | approved administrator-only access |
| SGAI-MON01 | SGAI-DB01 | exporter TCP 9187 only (no direct 5432) | PLANNED flow P-MON-DB; not an active rule |
| DMZ, Guest, Internet | SGAI-DB01 | any | deny |
| SGAI-WEB01/Nginx public path | SGAI-DB01 | HTTP/5432 | deny; never proxy |

```mermaid
flowchart LR
 AI[AI/App approved clients] -->|5432| DB[DB VLAN 50 / SGAI-DB01]
 MGMT[Management] -->|approved administration| DB
 DMZ[DMZ/Guest/Internet] -. deny .-> DB
```

Firewall rules and Docker network are not applied in this phase.
