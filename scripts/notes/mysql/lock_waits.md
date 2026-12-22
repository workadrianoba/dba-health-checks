---
title: MySQL lock waits: which connection is blocking the others
nav: Lock waits
description: Find who blocks whom on InnoDB row locks in MySQL 8 with performance_schema.data_lock_waits, and why an alert above innodb_lock_wait_timeout (50 s by default) never fires.
---
## What it measures

Transactions waiting for an InnoDB row lock, the table and index involved, and the connection that holds the lock. It uses `performance_schema.data_lock_waits` and `data_locks`, which replaced `information_schema.INNODB_LOCK_WAITS` and `INNODB_LOCKS` in MySQL 8.0.

## How to read the result

- `waiting_for` is how long the current wait has lasted, in seconds. This is the value the monitoring rule uses.
- `blocking_id` is the connection to look at. The same `blocking_id` on many rows is the root of the problem.
- `blocking_query` is `NULL` when the blocker is not running anything. That is the [idle in transaction](idle_in_transaction.md) case.
- A blocker can itself be waiting. If a `blocking_id` also appears as `waiting_id`, follow the chain.

## Caveats and false positives

- **Keep the thresholds below `innodb_lock_wait_timeout`.** It is 50 seconds by default: a statement that waits longer for one row lock fails with error 1205, so an alert set above that is almost never reached. The defaults, 15 and 40 seconds, fit the default timeout. Version 0.1.0 used 60 and 300; upgrade or pass `--threshold lock_waits=15:40`.
- One row per lock conflict: a waiter blocked by several transactions appears several times.
- Metadata lock waits are not listed. An `ALTER TABLE` stuck behind an open transaction shows `Waiting for table metadata lock` in [long-running queries](long_running_queries.md).
- Deadlocks do not stay here. InnoDB detects them and rolls one transaction back. The last one is in `SHOW ENGINE INNODB STATUS`.

## What to do next

1. Look at the blocking connection: who it is, and whether it is working or sleeping.
2. If it is safe to lose its uncommitted work, close it with `KILL <blocking_id>`. `KILL QUERY` is not enough for a sleeping connection, because the transaction stays open.
3. For metadata locks, use the `sys` view with an administrative account. It calls `sys` functions, so the monitoring account, which has no `EXECUTE` on `sys`, gets error 1356:

    ```sql
    SELECT object_schema, object_name, waiting_pid, blocking_pid, waiting_query
      FROM sys.schema_table_lock_waits;
    ```

4. For repeated waits, shorten the transactions and check that the `UPDATE` and `DELETE` statements use an index. InnoDB locks the rows it scans, so a missing index locks far more rows than the statement changes.
