---
title: PostgreSQL top queries by total time with pg_stat_statements
nav: Top queries
description: Find the PostgreSQL statements that use the most total execution time with pg_stat_statements, how to read calls, mean time, block reads and temp writes, and how to enable the extension.
---
## What it measures

The ten statements with the most total execution time recorded by the `pg_stat_statements` extension, with calls, total and mean time in milliseconds, rows, shared blocks read from outside shared buffers and temporary blocks written.

Total time is the best single measure of where the server spends its effort: a 2 ms query called a million times costs more than a 30 s report that runs once a day.

## How to read the result

- `total_ms` = `calls` × `mean_ms`, roughly. High `calls` with a low `mean_ms` points to the application (N+1 queries, missing caching); a high `mean_ms` points to the query plan.
- `shared_blks_read` is blocks read from the OS (page cache or disk). High values suggest missing indexes or large scans.
- `temp_blks_written` above 0 means the statement spills to disk; see [temporary files](temp_files.md).
- `query` is the normalized text: constants are replaced by `$1`, `$2`, so all executions of the same statement share one row. `queryid` identifies it.

## Caveats and false positives

- The extension must be in `shared_preload_libraries` (restart needed) and created with `CREATE EXTENSION pg_stat_statements` in the database you connect to. Without the extension in that database the check is skipped.
- The view has one row per database, user and statement, and shows statements from every database of the cluster. The same statement run by two roles appears twice.
- Statistics accumulate since the last `pg_stat_statements_reset()`. At most `pg_stat_statements.max` statements are tracked (default 5000); when more distinct statements show up, the least-executed ones are discarded.
- Only superusers and roles with the privileges of `pg_read_all_stats` (included in `pg_monitor`) see the query text of other users.
- The columns `total_exec_time` and `mean_exec_time` exist from PostgreSQL 13 (the version where planning and execution time were split). The check does not work on older versions.

## What to do next

1. Get the full text of a statement: `SELECT query FROM pg_stat_statements WHERE queryid = <queryid>;`
2. Run `EXPLAIN (ANALYZE, BUFFERS)` with representative parameter values.
3. To measure a change, reset and compare after a known interval (needs superuser or an explicit `GRANT` on the function):

    ```sql
    SELECT pg_stat_statements_reset();
    ```

4. Enable it if missing:

    ```text
    # postgresql.conf, then restart
    shared_preload_libraries = 'pg_stat_statements'
    ```

    ```sql
    CREATE EXTENSION pg_stat_statements;
    ```
