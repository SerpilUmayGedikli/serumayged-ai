-- Read-only future monitoring query; not executed in Phase 05.
SELECT datname, count(*) AS connections FROM pg_stat_activity GROUP BY datname;
