-- Read-only future monitoring query; not executed in Phase 05.
SELECT datname, blks_hit, blks_read FROM pg_stat_database WHERE datname IS NOT NULL;
