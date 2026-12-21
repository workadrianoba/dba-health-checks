---
title: Oracle blocking sessions query: find who is blocking whom
nav: Blocking sessions
description: An Oracle query on V$SESSION.BLOCKING_SESSION that lists waiting sessions with their blocker, wait event and SQL ID, plus how to find the root blocker and kill it safely.
---
## What it measures

Every session in `V$SESSION` whose `BLOCKING_SESSION` column is set, joined to the blocking session, with the wait event, how long the waiter has been waiting and the SQL IDs of both.

Lock waits make an application hang while the database looks quiet: CPU is low, sessions pile up on `enq: TX - row lock contention` or `enq: TM - contention`, and each new request queues behind the same blocker.

## How to read the result

- `event` is what the waiter is waiting on. `enq: TX - row lock contention` means it wants a row another transaction changed and has not committed. `enq: TM - contention` often means DML on a child table whose foreign key column has no index.
- `blocker_status = INACTIVE` means the blocker is doing nothing: it changed rows and its client has not committed. That is the most common root cause.
- Chains are possible (A blocks B, B blocks C). The session to look at is a `blocker_sid` that never appears as `waiter_sid`.
- `seconds_in_wait` is the time spent in the current wait.

## Caveats and false positives

- `BLOCKING_SESSION` is not only set for locks. Waits such as `log file sync` report the log writer as the blocker, so a background process with no username can appear as `blocker_user`. Those rows are about commit performance, not application locks.
- On RAC, `V$SESSION` shows the instance you are connected to, and the blocker may be on another instance (`BLOCKING_INSTANCE`). The join is on SID only, so a blocker on another instance is missed or matched to an unrelated local session with the same SID. Use `GV$SESSION` joined on both instance and SID on RAC.
- Oracle documents `SECONDS_IN_WAIT` as deprecated in favor of `WAIT_TIME_MICRO` and `TIME_SINCE_LAST_WAIT_MICRO`. It still works and is what the monitoring rule reads.
- The column is valid only when `BLOCKING_SESSION_STATUS = 'VALID'`.

## What to do next

1. See what the blocker is and what it last ran:

    ```sql
    SELECT sid, serial#, username, status, machine, program, prev_sql_id, last_call_et
      FROM v$session
     WHERE sid = 123;
    ```

    For an idle blocker, `PREV_SQL_ID` is usually the statement that took the lock.
2. Ask the owner to commit or roll back. If you have to end it, kill the session (needs the `ALTER SYSTEM` privilege; its transaction is rolled back, which can take time for a large transaction):

    ```sql
    ALTER SYSTEM KILL SESSION '123,45678' IMMEDIATE;
    ```

    On RAC add the instance: `'123,45678,@2'`.
3. For recurring `enq: TM - contention`, look for foreign keys without an index on the child table columns.
