---
title: Find redundant indexes in MySQL
nav: Redundant indexes
description: Find MySQL indexes covered by another index with sys.schema_redundant_indexes, why one index can appear on several rows, and what to check before dropping it.
---
## What it measures

Indexes whose columns are the leftmost part of another index on the same table, from `sys.schema_redundant_indexes`. An index on `(customer_id)` is redundant next to one on `(customer_id, created_at)`, because the second one can serve the same lookups.

## How to read the result

- `redundant_index_name` is the candidate to drop and `dominant_index_name` is the one that covers it.
- `sql_drop_index` is the statement suggested by `sys`. Treat it as a suggestion, not as a script to run.

## Caveats and false positives

- **One row is a pair, not an index.** An index covered by three others appears on three rows, so the count in `myhc check` can be higher than the number of indexes to drop.
- InnoDB adds the primary key columns to the end of every secondary index. An index on `(status)` works as `(status, id)` and can return rows ordered by `id`. The index on `(status, created_at)` cannot, so a query with `WHERE status = ? ORDER BY id` may start to sort.
- The shorter index is smaller, and a scan of it reads fewer pages. The gain is usually small, but it exists.
- Index hints that name the dropped index make the query fail.
- A foreign key needs an index whose first columns are the key columns. The wider index satisfies it when the columns come first and in the same order.

## What to do next

1. Count the distinct indexes:

    ```sql
    SELECT table_schema, COUNT(DISTINCT table_name, redundant_index_name) AS indexes
      FROM sys.schema_redundant_indexes
     GROUP BY table_schema;
    ```

2. Make the candidate invisible first, as described in [unused indexes](unused_indexes.md), and watch the queries on that table.
3. Drop them in small batches, starting with the tables that receive the most writes.
