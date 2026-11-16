# Enterprise Network Architecture (Fictional Lab Design)

All zones are a logical, unimplemented model for SERUMAYGED AI's 30-person Ankara office. Default inter-zone policy is deny; a zone never grants universal access.

| Zone | Purpose / assets | Required access | Prohibited by default |
|---|---|---|---|
| Corporate LAN | employee endpoints | HTTPS to DMZ, approved DNS | DB, management, backup administration |
| Server Network | SGAI-LNX01, DC01, MON01, AI01, MLO01 | management, monitoring, DNS | guest/DMZ initiated traffic |
| Management | administrator workstations | SSH/RDP to approved servers | general user access |
| AI & Research | approved research clients only (no servers; SGAI-AI01 and SGAI-MLO01 are in the Server Network, VLAN 20 - ADR-P21-005) | model service, approved PostgreSQL | backup/admin planes |
| Database | SGAI-DB01 | only approved app/AI clients | Corporate/Guest direct access |
| DMZ | SGAI-WEB01 | HTTPS from Corporate/Internet only in future | unsolicited internal access |
| Guest | visitor devices | Internet only | all internal RFC1918 zones |
| Backup | SGAI-BKP01 | approved backup flows to servers | user/Internet access |
| VPN | authenticated remote users | authorized named services | broad lateral access |

```mermaid
flowchart TB
  I[Internet] --> G[Router / Gateway] --> F[SGAI-NET01 Firewall]
  F --> V[VLAN / 802.1Q Layer]
  V --> C[Corporate LAN VLAN 10]
  V --> S[Server VLAN 20]
  V --> M[Management VLAN 30]
  V --> A[AI Research VLAN 40]
  V --> D[Database VLAN 50]
  V --> Z[DMZ VLAN 60]
  V --> G[Guest VLAN 70]
  V --> B[Backup VLAN 80]
  F --> P[VPN VLAN 90]
```

The diagram is not a deployed network. Router, firewall, VLAN and VPN configuration remain future, separately approved work.
