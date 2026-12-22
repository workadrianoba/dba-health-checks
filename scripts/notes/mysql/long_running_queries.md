---
title: Find long-running queries in MySQL
nav: Long-running queries
description: List MySQL client connections that have been running the same command for more than a minute, and stop one safely with KILL QUERY or max_execution_time.
---
## What it measures

Client connections that have been executing the same command for more than 60 seconds, from `performance_schema.processlist`. Sleeping connections, replication threads, binary log dump threads and the event scheduler are left out.

## How to read the result

- `running_for` is the `TIME` column of the process list: seconds in the current state. This is the value the monitoring rule uses.
- `state` tells you what the thread is doing. `Waiting for table metadata lock` means it is blocked, not working.
- `query` is the start of the statement text, cut at 80 characters.

## Caveats and false positives

- Backups (`mysqldump`), reports and `ALTER TABLE` can run for a long time by design. Compare with the job schedule before acting.
- Without the `PROCESS` privilege the query returns only your own connections, with no error. An empty result then proves nothing.

## What to do next

1. Get the plan of the running statement by its connection id: `EXPLAIN FOR CONNECTION 48211;`. For another account's connection this needs `PROCESS`.
2. Stop the statement and keep the connection, or close the connection as well. Killing another account's threads needs `CONNECTION_ADMIN`:

    ```text
    KILL QUERY 48211;
    KILL 48211;
    ```

    A statement that changed many InnoDB rows has to roll them back first, and that can take a long time.

3. Set a ceiling for reports with `max_execution_time` (milliseconds). It applies only to read-only `SELECT` statements:

    ```sql
    SELECT /*+ MAX_EXECUTION_TIME(30000) */ COUNT(*) FROM information_schema.TABLES;
    ```

In `myhc check` mode the 60-second floor is lowered to 0, so the perfdata carries the real maximum.
