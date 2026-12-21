---
title: Monitor Oracle long operations with V$SESSION_LONGOPS
nav: Long operations in progress
description: Track the progress and estimated time remaining of Oracle long operations (full scans, RMAN, Data Pump, index builds, statistics gathering) with V$SESSION_LONGOPS.
---
## What it measures

Rows of `V$SESSION_LONGOPS` that have not finished (`SOFAR < TOTALWORK`), with the operation, its target, the percentage done, elapsed seconds and Oracle's estimate of the seconds remaining.

Oracle records an operation in this view when it runs for more than 6 seconds. The documentation lists backup and recovery functions, statistics gathering and query execution steps among them, and more operations are added in each release. It is the simplest way to answer "how long until this finishes?".

## How to read the result

- `opname` describes the operation, for example `Table Scan`, `Hash Join`, `Sort Output`, `RMAN: incremental datafile backup`, `Gather Table's Index Statistics`.
- `target` is the object being processed, when there is one.
- `done_pct` is `SOFAR / TOTALWORK` in percent.
- `remaining_seconds` is `TIME_REMAINING`, an estimate based on the rate so far.

## Caveats and false positives

- The estimate assumes the rate so far continues. It is wrong when the work is uneven, for example a scan that reaches blocks that must be read from disk after a cached part.
- A long statement can show several operations one after another (scan, then hash join, then sort), each with its own row and estimate. The total time of the statement is not shown.
- Rows stay in the view after the operation ends; the check hides them by keeping only unfinished ones.

## What to do next

1. Join to the session to see which statement it belongs to:

    ```sql
    SELECT l.sid, l.opname, l.target, s.sql_id, s.username, s.program
      FROM v$session_longops l
      JOIN v$session s ON s.sid = l.sid AND s.serial# = l.serial#
     WHERE l.sofar < l.totalwork;
    ```

2. For SQL statements, look at the plan with `DBMS_XPLAN.DISPLAY_CURSOR`. For RMAN, `V$RMAN_STATUS` shows the job as a whole.
