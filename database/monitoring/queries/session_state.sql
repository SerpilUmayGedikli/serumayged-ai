-- Read-only future monitoring query; not executed in Phase 05.
SELECT state, count(*) AS sessions FROM pg_stat_activity GROUP BY state;
