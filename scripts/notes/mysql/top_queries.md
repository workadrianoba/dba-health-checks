---
title: Find the slowest and most expensive queries in MySQL
nav: Top queries
description: Rank MySQL statements by total execution time with events_statements_summary_by_digest, without the slow query log, and read rows examined against rows sent.
---
## What it measures

The ten statement digests with the most total execution time. A digest groups statements that differ only in their literal values, so a fast query executed a million times appears next to a slow one executed twice. It works without the slow query log.

## How to read the result

- `total_ms` is the ranking column: where the server spent its time. `mean_ms` is the time per execution.
- High `calls` with low `mean_ms` points to the application, often a query inside a loop. Low `calls` with high `mean_ms` points to the plan.
- `rows_examined` much larger than `rows_sent` usually means a missing index. Aggregations are the exception: they read many rows to return one.
- `no_index_used` counts the executions that did a scan without an index.

## Caveats and false positives

- The numbers cover the time since the last reset: server start or `TRUNCATE` of the table.
- The time includes waiting, for locks for example, not only work.
- The table has a fixed size (`performance_schema_digests_size`). When it is full, new statements are added to one row with a `NULL` digest. If that row is near the top, the ranking is incomplete.
- Backups and maintenance jobs appear as well.

## What to do next

1. Get a real example of the statement, with its values, to run `EXPLAIN`. The sample can contain personal data, so be careful where you paste it:

    ```sql
    SELECT SCHEMA_NAME, QUERY_SAMPLE_TEXT, QUERY_SAMPLE_SEEN
      FROM performance_schema.events_statements_summary_by_digest
     ORDER BY SUM_TIMER_WAIT DESC
     LIMIT 1;
    ```

2. Use `EXPLAIN ANALYZE` to compare estimated and real rows. It executes the query, so avoid it with a heavy statement in production.
3. To measure a change, take a snapshot before and after instead of truncating a table that other tools may use.
