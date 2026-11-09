# Windows Server AD vs Samba AD

| Criterion | Windows Server AD | Samba AD DC |
|---|---|---|
| License/cost | Windows license required | Open-source / zero additional cost |
| LDAP/Kerberos | mature | supported |
| Windows/GPO compatibility | highest | compatible core, advanced cases need testing |
| Linux integration | strong | strong standards-based integration |
| Management | RSAT/native tooling | Samba CLI + RSAT where compatible |
| Lab resources | Windows VM needs 3–4 GB profile | smaller Linux VM possible |
| Backup/restore | system-state aware Windows procedures | Samba-aware backup/restore procedure required |
| High availability | mature multi-DC operational model | possible, requires compatibility/operations testing |
| Operational complexity | familiar Windows administration path | Linux/Samba operational knowledge required |

Primary zero-budget lab recommendation: **Samba AD DC on a later isolated supported VM**, after compatibility tests. Windows Server AD remains the reference when licensed access and full GPO/Windows behavior are required. Neither runs in WSL2/Docker in this phase.
