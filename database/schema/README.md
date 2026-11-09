# Planned Schema and Migration Design

Schemas: `application` (application metadata), `ai_experiments` (non-sensitive run metadata), `model_registry` (model metadata/path references), `dataset_registry` (source/license/checksum metadata), and `system_audit` (bounded audit events). `users` is deliberately **NOT_DEFINED** until privacy/identity requirements are approved; no personal data model is created.

Naming: databases use lowercase `sgai_<purpose>`; schemas use lowercase singular/plural domain terms; tables use lowercase `snake_case`; migrations use `NNN_description.sql`. Migrations use ordered, reviewed files such as `001_initial_schema.sql`; create/apply/rollback happens only in separated future development/test environments. Rollback must be explicit, reviewed and data-loss assessed; never use ad-hoc production edits. Track schema version in the migration tool. Index foreign keys and observed query predicates; retain audit data by approved policy.

Connection policy: runtime uses short connection timeout and explicit transactions; connection pooling (PgBouncer) is future-only. Handle deadlocks by logging SQLSTATE, rolling back and retrying only idempotent, reviewed work. Autovacuum remains enabled; VACUUM/ANALYZE and WAL configuration require observed workload and a future approved deployment.
