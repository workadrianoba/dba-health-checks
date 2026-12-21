---
title: PostgreSQL blocking sessions: find who holds the lock
nav: Blocking sessions
description: A PostgreSQL query using pg_blocking_pids to list sessions waiting on a lock and the session that blocks each one, with how to find the root blocker and end it safely.
---
## What it measures

Every session that is waiting for a lock, paired with each session that blocks it. It uses `pg_blocking_pids(pid)`, which returns the process IDs blocking a given backend, and joins them back to `pg_stat_activity` to show who they are and what they ran.

Lock waits are the most common reason an application "hangs" while the server looks idle: CPU and I/O are low, connections pile up, and every new request queues behind the same lock.

## How to read the result

- One row per waiter and blocker pair. A session blocked by two others appears twice.
- `blocking_state` matters most. `idle in transaction` means the blocker finished its work and is waiting for its client to commit, which is the classic cause of long lock queues. `active` means the blocker is itself running, maybe slowly, maybe waiting on something else.
- Chains are common: A blocks B, B blocks C. The session to act on is the one that appears as `blocking_pid` but never as `waiting_pid`.
- `waiting_for` is `now() - query_start` of the waiting session. It is the run time of the waiting statement, not exactly the time spent waiting on the lock: a statement that ran for a while before it hit the lock shows a larger value.

## Caveats and false positives

- `pg_blocking_pids` also reports *soft* blocks: a session that does not hold the lock yet but is ahead in the wait queue with a conflicting request. A typical case is an `ALTER TABLE` waiting behind a long `SELECT`, with new `SELECT`s queued behind the `ALTER TABLE`. The `ALTER TABLE` is listed as a blocker even though the long `SELECT` is the root.
- A prepared transaction (`PREPARE TRANSACTION`) that holds a lock is reported by `pg_blocking_pids` as process ID 0. The join to `pg_stat_activity` drops it, so a session blocked only by a prepared transaction does not appear here. Look in `pg_prepared_xacts`.
- With parallel queries the function reports the leader's PID, so duplicate rows can appear.
- The PostgreSQL documentation notes that frequent calls to `pg_blocking_pids` can have some impact on performance, because it needs exclusive access to the lock manager's shared state for a short time. Running the check every minute or so is fine; running it in a tight loop is not.

## What to do next

1. Find the root blocker in the chain (a `blocking_pid` that is not waiting on anyone) and look at its transaction: `xact_start`, `state`, `application_name` in `pg_stat_activity`.
2. If it is idle in transaction or stuck, end it. Terminating rolls back its transaction:

    ```sql
    SELECT pg_terminate_backend(<blocking_pid>);
    ```

    This needs superuser, membership in the blocker's role or `pg_signal_backend`; `pg_monitor` is not enough.

3. For DDL on busy tables, set a `lock_timeout` in the session that runs the DDL so it gives up instead of queueing everyone behind it:

    ```sql
    SET lock_timeout = '5s';
    ALTER TABLE orders ADD COLUMN note text;
    ```

4. If idle-in-transaction blockers keep coming back, see [idle in transaction](idle_in_transaction.md).
