---
title: Oracle top SQL by CPU time from the shared pool
nav: Top SQL by CPU
description: Find the Oracle SQL statements that used the most CPU since they were loaded in the shared pool with V$SQLSTATS, without AWR or the Diagnostics Pack.
---
## What it measures

The ten statements in `V$SQLSTATS` with the most CPU time, with elapsed time, executions, average elapsed milliseconds per execution, buffer gets and disk reads. `V$SQLSTATS` is a base `V$` view and does not need the Diagnostics Pack.

When CPU on the database server is high, a handful of statements usually explains most of it. This check finds them without AWR.

## How to read the result

- `cpu_s` and `elapsed_s` are totals since the statement was loaded into the shared pool. Elapsed much larger than CPU means the statement spends its time waiting (I/O, locks, network).
- `ms_per_exec` separates statements that are expensive per call from statements that are cheap but executed millions of times.
- `buffer_gets` (logical reads) is the usual driver of CPU. A high value per execution points to an inefficient plan or a missing index.
- `sql_text` is the first 80 characters with whitespace collapsed.

## Caveats and false positives

- The numbers cover only what is in the shared pool now. A statement that was aged out or invalidated starts from zero, and a statement that ran heavily yesterday may be gone.
- Applications that build SQL with literals instead of bind variables spread the same work across many statements with different `sql_id`s, so none of them ranks high. Look at `FORCE_MATCHING_SIGNATURE` in `V$SQL` to group them.

## What to do next

1. Get the full text and the plan:

    ```sql
    SELECT sql_fulltext FROM v$sqlstats WHERE sql_id = '<sql_id>';
    SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR('<sql_id>'));
    ```

2. Compare `buffer_gets / executions` with the rows the statement returns. Thousands of gets per row usually mean a better access path exists.
3. If you own the Diagnostics Pack, AWR (`DBA_HIST_SQLSTAT`) shows how the statement behaved over time.
