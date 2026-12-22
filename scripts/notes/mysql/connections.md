---
title: MySQL connections against max_connections
nav: Connections
description: See how many MySQL connections are open, how close they are to max_connections, the peak since server start, and what to do before "Too many connections" (error 1040).
---
## What it measures

The number of client threads connected now (`Threads_connected`), the highest number since the server started (`Max_used_connections`) and the limit (`max_connections`). When the limit is reached, new clients get error 1040, `Too many connections`.

## How to read the result

- `used_pct` is `threads_connected` as a percentage of `max_connections`. This is the value the monitoring rule uses.
- `max_used_connections` shows whether the server already came close to the limit, even if it is quiet now. It resets at restart or with `FLUSH STATUS`.

## Caveats and false positives

- A connection pool keeps connections open on purpose. A steady, high number of sleeping connections can be the normal state of the pools added together.
- MySQL accepts one connection above `max_connections` for an account with `CONNECTION_ADMIN` (or the deprecated `SUPER`), so an administrator can still log in when the limit is reached.
- `used_pct` says nothing about load. Compare with [threads running](threads_running.md).

## What to do next

1. See who holds the connections:

    ```sql
    SELECT USER, SUBSTRING_INDEX(HOST, ':', 1) AS client, COMMAND, COUNT(*) AS n
      FROM performance_schema.processlist
     GROUP BY USER, client, COMMAND
     ORDER BY n DESC;
    ```

2. If one application holds far more than it needs, fix its pool size or its connection leak first.
3. `wait_timeout` closes non-interactive connections that stay idle longer than its value (8 hours by default). Lowering it cleans up leaked connections, but a pool must be able to handle a connection closed by the server.
4. Raise `max_connections` only after checking memory: each connection can allocate its own sort, join and read buffers.
