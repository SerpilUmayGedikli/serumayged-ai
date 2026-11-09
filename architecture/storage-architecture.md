# Storage Architecture

Initial low-resource choice is local ext4-backed WSL storage for disposable lab artifacts plus an external/user-provided encrypted target for future backup copies. ext4 is simple; XFS is a future Linux option. NFS/SMB require a separately secured server. ZFS adds checksums/snapshots/compression but needs supported OS, multiple disks and RAM; a single SSD is not RAID. MinIO is S3-compatible but one machine is not HA and is not an off-site solution by itself.
