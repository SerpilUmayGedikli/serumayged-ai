# Domain Topology

```mermaid
flowchart TB
 F[Forest: ad.serumayged.test] --> D[Domain: ad.serumayged.test]
 D --> DC[SGAI-DC01: planned AD DS + DNS]
 D --> O[OU: SERUMAYGED]
 O --> U[Users / Departments]
 O --> G[Groups]
 O --> C[Computers / Servers]
 O --> SA[ServiceAccounts]
 O --> A[AdministrativeAccounts]
```

No trust, child domain, domain join or replication topology is defined yet.
