# PostgreSQL Backup Design

`pg_dump --format=custom` is planned for a single database; plain SQL is reviewable but slower/larger; `pg_dumpall` is only for cluster-wide requirements. `pg_restore` supports selected database/schema objects. Physical backup, WAL archiving and PITR are future-only after storage, key and restore validation. Missing WAL, corruption, key loss or damaged backup requires an older verified copy; do not claim zero data loss.
