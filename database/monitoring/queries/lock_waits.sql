-- Read-only future monitoring query; not executed in Phase 05.
SELECT count(*) AS ungranted_locks FROM pg_locks WHERE NOT granted;
