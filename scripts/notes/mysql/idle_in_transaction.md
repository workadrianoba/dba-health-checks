---
title: MySQL idle transactions: find open transactions on sleeping connections
nav: Idle in transaction
description: Find InnoDB transactions left open by sleeping MySQL connections, see the locks they hold and why they delay purge, and close them safely.
---
## What it measures

InnoDB transactions whose connection has been in `Sleep` for more than 1 minute. The client opened a transaction, ran something and went away without `COMMIT` or `ROLLBACK`. The query joins `information_schema.INNODB_TRX` with the process list.

Why it matters:

- The transaction keeps its row locks. Other sessions that need those rows wait or fail with error 1205, `Lock wait timeout exceeded`.
- Under `REPEATABLE READ`, the default isolation level, a transaction keeps the snapshot from its first consistent read. Purge cannot remove row versions that snapshot may still need, so undo grows.
- It keeps metadata locks on the tables it used, which blocks `ALTER TABLE` on them.

The usual causes are an error path in the application that skips the rollback, a client with autocommit off, or a pool that returns connections with a transaction open.

## How to read the result

- `idle_for` is how long the connection has been sleeping. This is the value the monitoring rule uses.
- `trx_age` is the age of the whole transaction.
- `rows_locked` is an approximate count. `rows_modified` above 0 means that ending the session rolls work back.
- `last_query` is the last statement the connection ran, a good clue to where in the code the transaction was left open.

## Caveats and false positives

- A transaction with `rows_locked` and `rows_modified` at 0 blocks no rows, but it can still delay purge and `ALTER TABLE`.
- XA transactions left in the prepared state after their connection is gone are not listed, because they no longer belong to a connection. Check them with `XA RECOVER`.

## What to do next

1. See if purge is behind. The history list length is the number of undo log records waiting for purge:

    ```sql
    SELECT NAME, COUNT
      FROM information_schema.INNODB_METRICS
     WHERE NAME = 'trx_rseg_history_len';
    ```

2. Identify the application from `user`, `host` and `last_query`, and fix the path that leaves the transaction open.
3. If it is blocking others and it is safe to lose its uncommitted work, close the connection with `KILL <id>`. This rolls the transaction back.

MySQL has no timeout specific to idle transactions. `wait_timeout` closes any idle connection, with or without a transaction. In `myhc check` mode the 1-minute floor is lowered to 0.
