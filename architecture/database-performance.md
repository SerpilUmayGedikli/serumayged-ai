# Database Performance and Capacity Plan

Planning values, not applied settings: PostgreSQL container limit 1 GiB RAM / 0.75 CPU; initial `shared_buffers` 256 MiB, `effective_cache_size` 512 MiB, `work_mem` 4 MiB, `maintenance_work_mem` 64 MiB, and `max_connections` 30. They preserve the 7.6 GiB Docker and 16 GB host budget when database work runs without AI training, monitoring stack or VM labs.

Use parameterized queries, indexes supported by observed plans, `EXPLAIN (ANALYZE, BUFFERS)` only in controlled environments, and normal VACUUM/ANALYZE/autovacuum. PgBouncer is a future evaluation, not a deployed dependency. GPU/VRAM is irrelevant to PostgreSQL.
