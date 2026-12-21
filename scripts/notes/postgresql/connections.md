---
title: PostgreSQL connections vs max_connections: check usage by state
nav: Connections
description: Count PostgreSQL client connections by state (active, idle, idle in transaction) against max_connections, and learn how reserved slots and connection pools change the picture.
---
## What it measures

The number of client connections grouped by `state` from `pg_stat_activity`, next to the `max_connections` setting. Only `backend_type = 'client backend'` is counted, so autovacuum, WAL senders, the checkpointer and other background processes are left out.

When every slot is taken, new connections fail with `FATAL: sorry, too many clients already` (or a "remaining connection slots are reserved" message), which looks like an outage to the application even though the server is fine.

## How to read the result

- `active` sessions are running a statement now. A high count compared with the number of CPU cores usually means the server is saturated or sessions are waiting on locks.
- `idle` sessions are connected and doing nothing. Many idle sessions point to a connection pool sized larger than needed, or several application instances each holding their own pool.
- `idle in transaction` sessions hold locks and may hold back vacuum; see [idle in transaction](idle_in_transaction.md).
- `max_connections` repeats on every row; it is the server-wide limit.

## Caveats and false positives

- Part of `max_connections` is reserved: `superuser_reserved_connections` (default 3) for superusers and, from PostgreSQL 16, `reserved_connections` for roles with `pg_use_reserved_connections`. Ordinary roles run out of slots before the count reaches `max_connections`.
- The monitoring rule counts client sessions in every state, idle included, because an idle connection still uses a slot.
- Behind a pooler such as PgBouncer, the server sees the pool's connections, not the application's clients. The number here tells you how full the server is, not how many clients are waiting in the pooler.

## What to do next

1. Find who holds the connections:

    ```sql
    SELECT usename, application_name, client_addr, state, count(*)
      FROM pg_stat_activity
     WHERE backend_type = 'client backend'
     GROUP BY 1, 2, 3, 4
     ORDER BY 5 DESC;
    ```

2. If most are idle, reduce pool sizes in the applications or put a transaction-level pooler in front of the database.
3. Raising `max_connections` needs a restart, and each connection is a separate process with its own memory. `work_mem` applies per sort or hash operation, so more concurrent sessions also raise the worst-case memory use. Prefer pooling over a large `max_connections`.
4. To limit a single application, set a per-role or per-database limit:

    ```sql
    ALTER ROLE report_user CONNECTION LIMIT 20;
    ```
