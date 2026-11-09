# SGAI-BKP01 Backup Architecture (Planned)

SGAI-BKP01 is a planned Backup VLAN 80 logical service; current plan defines subnet `10.30.80.0/24` but no BKP01 IP/DNS allocation, therefore both are **NOT_DEFINED**. It coordinates least-privilege backup/restore identities, encrypted repositories, integrity verification, retention, restore evidence and monitoring. It does not receive unrestricted administrator/Domain Admin access.

3-2-1 is the target: three copies, two storage types, one off-site. The present single 1 TB SSD does not meet 3-2-1 and cannot survive host/SSD failure. Future off-site use requires a user-provided, secure, zero-cost/appropriate target; database dumps, keys and secrets never go to GitHub.
