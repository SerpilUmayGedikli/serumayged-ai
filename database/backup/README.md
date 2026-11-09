# Backup and Restore — Design Only

`backup-plan.sh` defaults to dry-run and prints a future `pg_dump` command only; it never connects, dumps or restores. A future restore uses an isolated target, `pg_restore`, checksum verification and documented owner approval. Full/logical/schema-only backups, encryption, retention, RPO/RTO, off-site storage and failure alerting are defined in `architecture/database-backup-strategy.md`.
