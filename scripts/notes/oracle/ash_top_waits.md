---
title: Oracle top wait events from ASH (last 30 minutes)
nav: Top wait events (ASH)
description: Find what Oracle sessions waited on in the last 30 minutes with V$ACTIVE_SESSION_HISTORY, grouped by wait class and event, and the Diagnostics Pack licensing it requires.
---
## What it measures

Samples from Active Session History (`V$ACTIVE_SESSION_HISTORY`) of the last 30 minutes, grouped by wait class and event, with the number of samples and each one's share. Samples on CPU have no event; the query labels them `CPU` / `ON CPU`.

ASH takes a snapshot of every active session once a second. A session counts as active when it is on CPU or waiting on an event outside the `Idle` wait class. The number of samples for an event is therefore close to the number of seconds of database time spent on it, which makes this the quickest answer to "what is the database doing right now?".

## How to read the result

- `pct` is the share of all samples. One event above 30 to 50% of the samples is where to start.
- Common classes: `User I/O` (reads of data blocks), `Concurrency` (latches, buffer busy waits, library cache), `Application` (row locks: `enq: TX - row lock contention`), `Commit` (`log file sync`), `Configuration` (log switches, space), `CPU`.
- `samples` divided by 1,800 (seconds in 30 minutes) gives the average number of sessions active on that event.

## Caveats and false positives

- **Licensing.** `V$ACTIVE_SESSION_HISTORY` belongs to the Oracle Diagnostics Pack, an extra-cost option of Enterprise Edition that is not available for Standard Edition. The toolkit skips this check unless you pass `--diagnostics-pack`, which states that you hold the license. The database does not stop you from querying it without the license, so the decision is yours.
- `V$ACTIVE_SESSION_HISTORY` covers the instance you are connected to. On RAC, use `GV$ACTIVE_SESSION_HISTORY` for all instances.
- The in-memory history is limited; on a busy system the oldest samples may already be gone before 30 minutes.
- High CPU in this list can be normal for a CPU-bound workload; compare with the number of CPUs.

## What to do next

1. Drill into the top event by SQL ID:

    ```sql
    SELECT sql_id, COUNT(*) AS samples
      FROM v$active_session_history
     WHERE sample_time > SYSTIMESTAMP - INTERVAL '30' MINUTE
       AND event = 'db file sequential read'
     GROUP BY sql_id
     ORDER BY samples DESC
     FETCH FIRST 10 ROWS ONLY;
    ```

2. For row lock waits, see [blocking sessions](blocking_sessions.md). For CPU, see [top SQL by CPU](top_sql_cpu.md).
3. Without the Diagnostics Pack, `V$SESSION` and `V$SYSTEM_EVENT` give a cruder view of the same information.
