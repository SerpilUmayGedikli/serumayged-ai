# Active Directory Design

All AD DS components are **PLANNED**. One DC is a learning baseline, not production resiliency; replication requires a future second DC and capacity review. Forest/domain are `ad.serumayged.test`; DNS integration supports domain controller discovery. OUs scope delegated management and GPOs; users, groups, computers, servers and service accounts remain separate. LDAP is directory access; Kerberos is preferred authentication; NTLM is legacy fallback to minimize and audit.
