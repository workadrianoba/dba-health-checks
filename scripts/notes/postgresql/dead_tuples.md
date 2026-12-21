---
title: PostgreSQL dead tuples and autovacuum: find tables that need vacuum
nav: Dead tuples and vacuum
description: List PostgreSQL tables with the most dead rows from pg_stat_user_tables, with last vacuum and autovacuum times, and learn why dead tuples pile up and how to tune autovacuum per table.
---
## What it measures

The 20 tables in the current database with the most dead rows (`n_dead_tup` above 1,000), from `pg_stat_user_tables`, with their dead-row percentage and when `VACUUM`, autovacuum and autoanalyze last ran.

An `UPDATE` or `DELETE` leaves the old row version in place as a dead tuple. Vacuum makes that space reusable. When vacuum falls behind, tables and indexes grow (bloat), scans read more pages and index-only scans lose effectiveness because the visibility map is out of date.

## How to read the result

- `n_dead_tup` and `n_live_tup` are estimates maintained by the statistics system, not exact counts.
- `dead_pct` is dead rows as a share of live plus dead rows.
- `last_autovacuum` empty or old on a table with many dead rows means autovacuum is not reaching it or not finishing. `last_vacuum` is a manual `VACUUM`.
- Autovacuum vacuums a table when its dead rows exceed `autovacuum_vacuum_threshold + autovacuum_vacuum_scale_factor * reltuples`. With the defaults (50 and 0.2), that is about 20% of the table, so on a large table millions of dead rows are normal between runs. PostgreSQL 18 adds `autovacuum_vacuum_max_threshold`, which caps that number for very large tables.

## Caveats and false positives

- Because of the 20% default scale factor, a busy table can sit near 20% dead rows right before autovacuum starts, which is the default WARNING level of the rule. A warning on a table whose `last_autovacuum` is recent is usually that cycle, not a problem.
- The query returns the top 20 tables by number of dead rows, and the rule looks only at those with at least 10,000 dead rows. A small table with a high percentage but fewer dead rows than the top 20 does not appear.
- Vacuum can only remove rows that no transaction can still see. A long transaction, a session [idle in transaction](idle_in_transaction.md), an old replication slot or a standby with `hot_standby_feedback = on` keeps dead rows alive. In that case `last_autovacuum` is recent and `n_dead_tup` stays high.
- Plain `VACUUM` makes space reusable inside the table; it does not return it to the operating system, except for empty pages at the end of the file.

## What to do next

1. If autovacuum runs but the dead rows stay, look for what holds the xmin horizon back:

    ```sql
    SELECT pid, state, xact_start, backend_xmin
      FROM pg_stat_activity WHERE backend_xmin IS NOT NULL ORDER BY age(backend_xmin) DESC;
    SELECT slot_name, active, xmin, catalog_xmin FROM pg_replication_slots;
    ```

2. Vacuum a table by hand when needed (it does not block reads or writes):

    ```sql
    VACUUM (VERBOSE, ANALYZE) public.orders;
    ```

3. For large, frequently updated tables, lower the scale factor for that table only:

    ```sql
    ALTER TABLE public.orders SET (autovacuum_vacuum_scale_factor = 0.02);
    ```

4. If autovacuum is constantly busy, raise `autovacuum_vacuum_cost_limit` or `autovacuum_max_workers`. [Key settings](key_settings.md) shows their current values.
