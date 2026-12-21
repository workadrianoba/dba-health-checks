---
title: Review key PostgreSQL settings: memory, autovacuum and checkpoints
nav: Key settings
description: Show the PostgreSQL settings that matter most for memory, autovacuum, checkpoints and timeouts from pg_settings, with the unit and the source of each value.
---
## What it measures

The current value, unit and source of fifteen settings from `pg_settings`: `shared_buffers`, `effective_cache_size`, `work_mem`, `maintenance_work_mem`, `max_connections`, `random_page_cost`, `max_wal_size`, `checkpoint_timeout`, `autovacuum`, `autovacuum_max_workers`, `autovacuum_vacuum_scale_factor`, `autovacuum_vacuum_cost_limit`, `idle_in_transaction_session_timeout`, `statement_timeout` and `shared_preload_libraries`.

It is a quick way to see whether a server still runs with defaults and where each value comes from.

## How to read the result

- `setting` is expressed in `unit`. `shared_buffers = 16384` with unit `8kB` is 128 MB; `work_mem = 4096` with unit `kB` is 4 MB. `SHOW shared_buffers;` prints the same value in a readable form.
- `source` tells you where the value was set: `default`, `configuration file` (includes values written by `ALTER SYSTEM` to `postgresql.auto.conf`), `command line`, `database`, `user`, `database user`, `session` and so on.
- `autovacuum_vacuum_cost_limit = -1` means it uses `vacuum_cost_limit`.
- `shared_preload_libraries` shows whether `pg_stat_statements` and similar extensions are loaded.

## Caveats and false positives

- The values are those of the session running the check. Settings made with `ALTER ROLE ... SET` or `ALTER DATABASE ... SET` show the value for the monitoring role and database, which may differ from what the application gets.
- pg-health-check sets `statement_timeout` in its own session (30 s by default, `--statement-timeout`), so this check shows that value with source `session`, not the server's setting.
- `effective_cache_size` allocates nothing; it is the planner's estimate of the cache available (shared buffers plus OS cache).

## What to do next

1. Look for values still at `default` on a production server, especially `shared_buffers`, `effective_cache_size` and `maintenance_work_mem`.
2. Size memory together: `shared_buffers`, the OS cache (`effective_cache_size` should reflect it) and `work_mem` times the number of concurrent operations must fit in RAM.
3. Check `pending_restart` before assuming a change is active:

    ```sql
    SELECT name, setting, pending_restart FROM pg_settings WHERE pending_restart;
    ```

4. Set `idle_in_transaction_session_timeout` if [idle in transaction](idle_in_transaction.md) sessions keep showing up.
