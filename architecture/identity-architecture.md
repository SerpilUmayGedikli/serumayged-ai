# Identity Architecture — PLANNED

SGAI-DC01 is a planned central identity service: Active Directory Domain Services, integrated internal DNS, LDAP/Kerberos and Group Policy. Domain/forest: `ad.serumayged.test`; NetBIOS: `SERUMAYGED`. It belongs to Server VLAN 20 (`10.30.20.0/24`), with planned address `10.30.20.10`. Nothing is installed.

```mermaid
flowchart LR
 U[Users / managed endpoints] --> DC[SGAI-DC01 planned AD/DNS]
 DC --> OU[OUs, groups and GPOs]
 OU --> L[SGAI-LNX01 future SSSD]
 OU --> W[Approved Windows services]
 W --> S[Web/AI/MLOps service identities]
```

Identity is separate from application/database credentials. No component receives Domain Admin by default.
