---
title: Find long-running sessions and SQL in Oracle
nav: Long-running active sessions
description: List Oracle user sessions that have been active on the same call for more than 60 seconds with V$SESSION.LAST_CALL_ET, with SQL ID and wait event, and what to do with them.
---
## What it measures

User sessions in `V$SESSION` with `STATUS = 'ACTIVE'` whose current call started more than 60 seconds ago (`LAST_CALL_ET > 60`), excluding the session running the check. It shows the SQL ID, the current wait event, the machine and the program.

Long calls are normal for batch jobs and reports. They are worth a look when an OLTP statement suddenly takes minutes (a plan change), when they hold locks others wait for, or when they read undo for so long that they risk `ORA-01555: snapshot too old`.

## How to read the result

- `active_seconds` is `LAST_CALL_ET`: for an active session, the seconds since it became active, which is since the current call from the client started.
- `event` is the current wait. A session on CPU shows the last event it waited on, so read it together with `V$SESSION.STATE` if it matters.
- `sql_id` is the statement running now.

## Caveats and false positives

- `LAST_CALL_ET` measures the client call, not one SQL statement. A PL/SQL block or a scheduler job that runs many short statements in one call appears as one long-running session, with `sql_id` changing between samples.
- `TYPE = 'USER'` includes scheduler job sessions and RMAN channels. Long values for them are often expected.
- In `odt check` the 60-second floor of the query stays; the rule's default thresholds (1 hour and 4 hours) are much higher anyway.

## What to do next

1. Look at the plan in memory and compare with what you expect:

    ```sql
    SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR('<sql_id>', NULL, 'TYPICAL'));
    ```

2. Check progress if it is a large scan, sort or RMAN step: see [long operations](long_operations.md).
3. If it is blocked, see [blocking sessions](blocking_sessions.md).
4. To stop it, cancel the current call without killing the session (18c and later) or kill the session:

    ```sql
    ALTER SYSTEM CANCEL SQL '123, 45678';
    ALTER SYSTEM KILL SESSION '123,45678' IMMEDIATE;
    ```
