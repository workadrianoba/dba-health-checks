---
title: Find long-running queries in PostgreSQL
nav: Long-running queries
description: List PostgreSQL queries that have been active for more than 60 seconds with pg_stat_activity, see what they wait on, and decide whether to cancel them or tune them.
---
## What it measures

Client queries in state `active` that started more than 60 seconds ago, read from `pg_stat_activity`. Only `backend_type = 'client backend'` is included, so autovacuum workers, WAL senders and background workers are left out, and the session running the check excludes itself.

A long query is not a problem by itself: reports and maintenance can take minutes. It becomes one when it holds locks others need, keeps an old snapshot that stops vacuum from removing dead rows, or is an OLTP query that should take milliseconds.

## How to read the result

- `running_for` is `now() - query_start`: how long the current statement has been running.
- `wait_event_type` and `wait_event` show what the backend is waiting on right now. Empty means it is not waiting, usually running on CPU. `Lock` means it is blocked by another session (see [blocking sessions](blocking_sessions.md)); `IO` means it is reading or writing data files; `Client` means it is waiting on the client to read results or send data.
- `query` is the first 80 characters of the statement, with whitespace collapsed.

## Caveats and false positives

- `pg_dump` runs long `COPY ... TO stdout` statements, and a manual `VACUUM`, `CREATE INDEX` or `REINDEX` is a client backend too. They show up here and are usually expected.
- A query in a long `REPEATABLE READ` or `SERIALIZABLE` transaction can be short while its transaction is old. This check looks at statement time only; `xact_start` in `pg_stat_activity` gives the transaction age.

## What to do next

1. Look at the plan of the statement with `EXPLAIN` (or `EXPLAIN (ANALYZE, BUFFERS)` on a copy of the data, since `ANALYZE` executes it).
2. For maintenance commands, the progress views show how far along they are: `pg_stat_progress_vacuum`, `pg_stat_progress_create_index` (PostgreSQL 12+), `pg_stat_progress_copy` (PostgreSQL 14+).
3. To stop a statement and keep the session, cancel it; to end the session, terminate it. Both need superuser, membership in the session's role or `pg_signal_backend`:

    ```sql
    SELECT pg_cancel_backend(48211);
    SELECT pg_terminate_backend(48211);
    ```

4. To cap runaway statements for an application, set `statement_timeout` for its role instead of globally:

    ```sql
    ALTER ROLE app_rw SET statement_timeout = '5min';
    ```

In `pghc check` mode the 60-second floor is lowered to 0, so the rule always sees the longest active query. When run by hand, the query uses 60 seconds unless the custom setting `pghc.long_running_min` is set in the session.
