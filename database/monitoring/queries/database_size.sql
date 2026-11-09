-- Read-only future monitoring query; not executed in Phase 05.
SELECT datname, pg_database_size(datname) AS bytes FROM pg_database;
