---
title: Oracle TEMP usage by session: find who is using temporary space
nav: Temp usage by session
description: Find which Oracle sessions hold temporary segments with V$TEMPSEG_USAGE, how much each one uses and for what (sort, hash, temporary tables), before ORA-01652 hits.
---
## What it measures

Every session that currently holds space in a temporary tablespace, from `V$TEMPSEG_USAGE` joined to `V$SESSION`, with the space in MB and the type of segment, largest first.

Temporary space is used by sorts and hash joins that do not fit in the PGA, by global temporary tables and by temporary LOBs. When a temporary tablespace is exhausted, the statement that needs more fails with `ORA-01652: unable to extend temp segment`, which often hits a different session from the one using most of the space.

## How to read the result

- `segtype` tells you what the space is for: `SORT` and `HASH` for work areas of a running statement, `DATA` and `INDEX` for global temporary tables, `LOB_DATA` and `LOB_INDEX` for temporary LOBs.
- `temp_mb` is the space allocated to that segment.
- `sql_id` comes from `V$SESSION` and is the statement the session is running now.

## Caveats and false positives

- `V$SESSION.SQL_ID` is the current statement, which is not necessarily the one that created the segment. `V$TEMPSEG_USAGE.SQL_ID_TEMPSEG` holds the SQL ID of the statement that created the temporary segment; use it when the two differ.
- Global temporary table data stays allocated until commit (`ON COMMIT DELETE ROWS`) or until the session ends (`ON COMMIT PRESERVE ROWS`), even if the session is idle.
- The result is a snapshot. A sort that peaked a minute ago and finished does not show up.

## What to do next

1. Compare with the size of the temporary tablespace:

    ```sql
    SELECT tablespace_name, ROUND(tablespace_size / 1024 / 1024) AS size_mb,
           ROUND(allocated_space / 1024 / 1024) AS allocated_mb,
           ROUND(free_space / 1024 / 1024) AS free_mb
      FROM dba_temp_free_space;
    ```

    `DBA_TEMP_FREE_SPACE` reports `TABLESPACE_SIZE`, `ALLOCATED_SPACE` and `FREE_SPACE` in bytes.
2. Look at the plan of the heavy statement: `SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR('<sql_id>'));`. Large sorts and hash joins on big row sources are the usual cause.
3. If the workload is legitimate, review `PGA_AGGREGATE_TARGET` and add a tempfile:

    ```sql
    ALTER TABLESPACE temp ADD TEMPFILE '/u02/oradata/ORCL/temp02.dbf' SIZE 4G AUTOEXTEND ON NEXT 1G MAXSIZE 32G;
    ```
