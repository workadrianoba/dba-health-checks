---
title: PostgreSQL temp files and work_mem: find queries spilling to disk
nav: Temporary files
description: Measure PostgreSQL temporary file usage per database from pg_stat_database, understand how work_mem applies per operation, and find the queries that spill to disk.
---
## What it measures

The number and total size of temporary files written per database since statistics were last reset, from `pg_stat_database.temp_files` and `temp_bytes`. Databases that never wrote one are left out.

A sort, hash join, hash aggregate or similar operation that needs more memory than its limit writes the overflow to temporary files. Disk is much slower than memory, so queries that spill often are slower than they need to be, and heavy spilling adds I/O load for everyone.

## How to read the result

- `temp_files` counts files, `temp_size` their total size, both accumulated since `stats_reset`.
- What matters is the rate. Compare two samples to see how much is written per hour.
- `work_mem` is the memory limit **per operation**, not per query or per session. A query with three sorts and two hash joins can use up to five times `work_mem` (more for hash operations, which may use `work_mem * hash_mem_multiplier`), and parallel workers each get their own.

## Caveats and false positives

- Every temporary file is counted, whatever created it. `CREATE INDEX`, `CLUSTER` and other maintenance that sorts large data writes temporary files by design, limited by `maintenance_work_mem` instead of `work_mem`.
- The totals are cumulative: one large report months ago can dominate the numbers.

## What to do next

1. Log the statements that write temp files. `log_temp_files = 0` logs every temporary file with its size and the statement; a higher value (in kB) logs only large ones:

    ```sql
    ALTER SYSTEM SET log_temp_files = '10MB';
    SELECT pg_reload_conf();
    ```

2. With `pg_stat_statements`, the `temp_blks_written` column (also shown by [top queries](top_queries.md)) points to the statements that spill most.
3. Look at the plan with `EXPLAIN (ANALYZE, BUFFERS)`: sort nodes show `Sort Method: external merge  Disk: ...` when they spill.
4. Fix the query first (an index that avoids the sort, fewer rows). Raise `work_mem` for the role or session that needs it rather than globally, because the global value is multiplied by every operation of every connection:

    ```sql
    ALTER ROLE report_user SET work_mem = '256MB';
    ```
