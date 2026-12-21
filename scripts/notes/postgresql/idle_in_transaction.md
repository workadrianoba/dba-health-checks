---
title: PostgreSQL idle in transaction: how to find and fix
nav: Idle in transaction
description: Find PostgreSQL sessions stuck idle in transaction with one pg_stat_activity query, understand why they hurt locks and vacuum, and stop them with idle_in_transaction_session_timeout.
---
## What it measures

A session is *idle in transaction* when it ran `BEGIN` (or a statement with autocommit off), finished its last statement and is now waiting for the client without a `COMMIT` or `ROLLBACK`. The check lists such sessions from `pg_stat_activity` whose state has not changed for more than 1 minute. The `state LIKE 'idle in transaction%'` filter also catches `idle in transaction (aborted)`, the state of a transaction where a statement failed and the client has not rolled back yet.

Why it matters:

- Every lock the transaction took is held until it ends. Even a plain `SELECT` keeps an `AccessShareLock` on the tables it read, which blocks `ALTER TABLE`, `DROP`, `TRUNCATE` and anything else that needs an exclusive lock, and everything queued behind them.
- If the transaction has a transaction ID or a snapshot (`backend_xid` or `backend_xmin` set in `pg_stat_activity`), vacuum cannot remove rows that became dead after that point. Tables bloat and the transaction ID horizon stops advancing.
- The session keeps a connection slot.

The usual cause is application code that opens a transaction and then waits on something else (a remote call, user input, an exception path that skips the rollback), or a connection pool that returns connections with an open transaction.

## How to read the result

- `idle_for` is the time since the session's state last changed, which here means since its last statement finished. This is the value the monitoring rule uses.
- `xact_age` is the age of the whole transaction. A large `xact_age` with a small `idle_for` means a long transaction that is still sending statements now and then.
- `application_name`, `client_addr` and `usename` tell you which application and host to look at.
- `last_query` is the last statement the session ran, not the one that is still pending. It is often the best clue to where in the code the transaction was left open.

## Caveats and false positives

- Interactive sessions (psql, a GUI client with autocommit off) show up here whenever someone forgets to commit. They are real; the fix is to ask the user to commit or roll back.
- Some batch tools hold a transaction on purpose between steps. Check `xact_age` together with what the job is supposed to do before you terminate it.
- A read-only transaction in `READ COMMITTED` does not hold a snapshot between statements, so it does not hold back vacuum the way a transaction with a `backend_xid` or a `REPEATABLE READ` snapshot does. It still holds its locks.

## What to do next

1. See whether the session holds back vacuum and what it locks:

    ```sql
    SELECT pid, backend_xid, backend_xmin, age(backend_xmin) AS xmin_age
      FROM pg_stat_activity
     WHERE state LIKE 'idle in transaction%';

    SELECT locktype, relation::regclass, mode, granted
      FROM pg_locks
     WHERE pid = 48211;
    ```

2. If it is safe to end it, terminate the session (this rolls back its transaction). The `pg_monitor` role cannot do this; you need superuser, membership in the session's role or the `pg_signal_backend` role:

    ```sql
    SELECT pg_terminate_backend(48211);
    ```

3. Prevent it with `idle_in_transaction_session_timeout`, which terminates any session idle in a transaction for longer than the limit. Setting it per role or per database limits the blast radius:

    ```sql
    ALTER ROLE app_rw SET idle_in_transaction_session_timeout = '10min';
    ```

4. Fix the application path that leaves the transaction open. `application_name` and `last_query` usually point to it.

In `pghc check` mode the 1-minute floor is lowered to 0, so the rule sees every idle-in-transaction session and the perfdata carries the real maximum. When run by hand, the query uses 1 minute unless the custom setting `pghc.idle_in_transaction_min` is set in the session.
