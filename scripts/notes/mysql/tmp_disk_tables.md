---
title: MySQL temporary tables on disk: Created_tmp_disk_tables
nav: Temporary tables on disk
description: Read Created_tmp_disk_tables in MySQL 8, how the TempTable engine changed what it counts, and how to find the queries that create temporary tables.
---
## What it measures

How many internal temporary tables MySQL created since it started, and how many of them on disk. The server creates them by itself for operations such as `GROUP BY`, `DISTINCT`, `UNION` and derived tables when an index does not solve the query.

## How to read the result

- `disk_pct` is the share created on disk. Read it together with `tmp_disk_tables`: 50% of 10 tables does not matter.
- `tmp_mem_engine` is the in-memory engine. `TempTable` is the default since 8.0.
- `temptable_max_ram` is the memory that all TempTable tables together can use. `tmp_table_size` limits each one from 8.0.28 on.

## Caveats and false positives

- **A low number does not prove that nothing goes to disk.** When TempTable exceeds its memory it can overflow into memory-mapped files, and those are not counted. This is on by default in 8.0 (`temptable_use_mmap`) and off in 8.4.
- The counters are cumulative since server start. Compare two samples to see the present.
- Files written by large sorts are another matter: see the `Sort_merge_passes` status variable.

## What to do next

1. Find the statements that do it:

    ```sql
    SELECT SCHEMA_NAME, COUNT_STAR, SUM_CREATED_TMP_DISK_TABLES,
           LEFT(DIGEST_TEXT, 80) AS query
      FROM performance_schema.events_statements_summary_by_digest
     WHERE SUM_CREATED_TMP_DISK_TABLES > 0
     ORDER BY SUM_CREATED_TMP_DISK_TABLES DESC
     LIMIT 10;
    ```

2. Look for `Using temporary` in their `EXPLAIN`. An index that matches the `GROUP BY` often removes the temporary table.
3. Raise the memory limits only after that. `tmp_table_size` applies to each temporary table, so many sessions multiply it.
