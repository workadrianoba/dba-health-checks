---
title: Find the largest tables in PostgreSQL (with index and TOAST size)
nav: Largest tables
description: List the 15 largest PostgreSQL tables in a database, split into heap, indexes and TOAST, with a row estimate, using pg_total_relation_size.
---
## What it measures

The 15 largest tables, materialized views and partitioned tables in the current database, by `pg_total_relation_size`, with the size split into:

- `heap`: the main table file (`pg_relation_size`);
- `indexes`: all indexes of the table (`pg_indexes_size`);
- `toast`: the TOAST table that stores large values out of line, with its index;
- `est_rows`: `pg_class.reltuples`, the planner's row estimate.

System schemas (`pg_catalog`, `information_schema`, `pg_toast*`) are excluded.

## How to read the result

- `total` is heap, indexes and TOAST together.
- Indexes larger than the heap are worth a look: too many indexes, bloated indexes or wide multi-column indexes.
- A large `toast` means big `text`, `bytea` or `jsonb` values. Those are read only when the query asks for the column.

## Caveats and false positives

- `est_rows` is an estimate updated by `VACUUM`, `ANALYZE` and some DDL. It is `-1` for a table that has never been vacuumed or analyzed.
- A partitioned table has no storage of its own: its row shows sizes close to 0, and each partition appears as a separate table.
- The size includes free space inside the files, so a table that had many rows deleted still shows its old size. See [dead tuples](dead_tuples.md).

## What to do next

1. For a table that is growing, sample this check over time or store `pg_total_relation_size` per day.
2. For a table with more dead space than expected, see [dead tuples](dead_tuples.md); to give space back to the OS you need `VACUUM FULL` (exclusive lock) or `pg_repack`.
3. For large tables that only receive new rows and are queried by time, consider partitioning so that old data can be dropped with `DROP TABLE` or `DETACH PARTITION` instead of `DELETE`.
