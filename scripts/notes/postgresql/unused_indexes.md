---
title: Find unused indexes in PostgreSQL
nav: Unused indexes
description: A PostgreSQL query that lists indexes never scanned since the last statistics reset, ordered by size, and the checks to make on standbys and constraints before you drop one.
---
## What it measures

Indexes in the current database whose `idx_scan` counter in `pg_stat_user_indexes` is 0, meaning no query has used them since statistics were last reset. Unique indexes, primary keys and indexes that back a constraint (for example an exclusion constraint) are left out, because they enforce rules even when no query reads them. The 20 largest are listed.

An unused index still costs: every `INSERT` and every `UPDATE` that cannot be done as a HOT update has to maintain it, it takes disk space and backup time, and it competes for cache.

## How to read the result

- `index_size` is the space you get back by dropping it.
- `idx_scan` is always 0 here; the column is shown so the result is self-explanatory when exported.
- The rows are sorted by size, largest first, which is usually the order in which they are worth investigating.

## Caveats and false positives

- Statistics only cover the server you are connected to. An index unused on the primary may serve queries on a read replica. Run the check on every standby before dropping anything.
- The counter starts at the last statistics reset. Statistics are kept across a clean restart but are reset after a crash, an immediate shutdown or a restore from a base backup, and by `pg_stat_reset()`. Look at `stats_reset` in `pg_stat_database` to know how much history you have. An index used only by a monthly or yearly job can show 0 if the window is short.
- A newly created index has `idx_scan = 0` until the first query uses it.
- An index can matter to the planner without being scanned, for example an expression index whose statistics improve row estimates. This is rare, but test the important queries after dropping.

## What to do next

1. Confirm the window: `SELECT datname, stats_reset FROM pg_stat_database WHERE datname = current_database();`
2. On PostgreSQL 16 and later, `pg_stat_user_indexes.last_idx_scan` shows when the index was last used, if ever.
3. Check the same index on every standby.
4. Save the definition, then drop it without blocking writes:

    ```sql
    SELECT pg_get_indexdef('public.orders_status_idx'::regclass);
    DROP INDEX CONCURRENTLY public.orders_status_idx;
    ```

    `DROP INDEX CONCURRENTLY` cannot run inside a transaction block.
