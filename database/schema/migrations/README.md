# Migration Files — Static Examples

`001_initial_schema.sql` is syntax-oriented design content; no PostgreSQL parser or database executed it. A future migration tool runs reviewed forward/rollback migrations only in separate development/test environments. Database release/change approval, backups and rollback impact review are required before production-like use.
