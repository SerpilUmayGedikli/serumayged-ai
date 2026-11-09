# Automation Execution Policy

Default mode is `audit`. `dry-run` must not intentionally change a target but module behavior must be reviewed. `apply` is prohibited in Phase 09 and requires separate user approval, target scope, backup, rollback and change record. Idempotency means a desired-state task has no additional effect on repeat execution.
