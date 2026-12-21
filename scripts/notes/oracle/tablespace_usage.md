---
title: Oracle tablespace usage including autoextend
nav: Tablespace usage
description: Check Oracle tablespace usage against the real maximum size, autoextend included, with DBA_TABLESPACE_USAGE_METRICS, and add space before ORA-01653 or ORA-01654 stops inserts.
---
## What it measures

Used space of every tablespace against its maximum possible size, from `DBA_TABLESPACE_USAGE_METRICS`, converted to MB with the tablespace block size and sorted by `used_pct`.

The common mistake when checking tablespaces is to compare used space with the current size of the datafiles. A tablespace whose files are 99% full but can autoextend to ten times their size is fine; one at 70% with autoextend off and a fast-growing table is not. `DBA_TABLESPACE_USAGE_METRICS` measures against the maximum size, which takes autoextend into account.

When a tablespace cannot grow, inserts and index maintenance fail with errors such as `ORA-01653: unable to extend table` or `ORA-01654: unable to extend index`.

## How to read the result

- `max_mb` is `TABLESPACE_SIZE`: with autoextend files, the size the tablespace can grow to; with only fixed-size files, the sum of their sizes.
- `used_mb` is the space allocated to segments (extents), not the data inside them. A table that had rows deleted keeps its extents.
- `used_pct` is used space as a percentage of the maximum size.
- `contents` is `PERMANENT`, `TEMPORARY` or `UNDO`. The monitoring rule ignores `TEMPORARY` and `UNDO`.

## Caveats and false positives

- For an `UNDO` tablespace, Oracle documents that `USED_SPACE` includes expired and unexpired undo, so a full-looking undo tablespace is often normal: expired undo is reused. That is why the rule skips it. For temporary tablespaces, see [temp usage](temp_usage.md).
- According to the Oracle Database Reference (19c), the maximum size also takes into account the free space of the underlying storage (file system or ASM) and, in a CDB, the `MAX_PDB_STORAGE` limit of the PDB. A tablespace can therefore show a higher `used_pct` than its datafile settings suggest when the disk is short of space.
- A smallfile datafile holds at most about 4 million (2^22) blocks, about 32 GB with an 8 KB block size. Autoextend cannot take a file beyond that, so a tablespace with one smallfile datafile is capped there even with `MAXSIZE UNLIMITED`.

## What to do next

1. See which segments use the space:

    ```sql
    SELECT owner, segment_name, segment_type, ROUND(bytes / 1024 / 1024) AS mb
      FROM dba_segments
     WHERE tablespace_name = 'APP_DATA'
     ORDER BY bytes DESC
     FETCH FIRST 20 ROWS ONLY;
    ```

2. Check the datafiles and their autoextend limits:

    ```sql
    SELECT file_name, ROUND(bytes / 1024 / 1024) AS mb, autoextensible,
           ROUND(maxbytes / 1024 / 1024) AS max_mb
      FROM dba_data_files
     WHERE tablespace_name = 'APP_DATA';
    ```

3. Add space: raise `MAXSIZE`, resize a file, or add a datafile (check disk space first):

    ```sql
    ALTER DATABASE DATAFILE '/u02/oradata/ORCL/app_data01.dbf' AUTOEXTEND ON NEXT 1G MAXSIZE 30G;
    ALTER TABLESPACE app_data ADD DATAFILE '/u02/oradata/ORCL/app_data02.dbf' SIZE 1G AUTOEXTEND ON NEXT 1G MAXSIZE 30G;
    ```

    With Oracle Managed Files (`DB_CREATE_FILE_DEST` set), `ALTER TABLESPACE app_data ADD DATAFILE SIZE 1G AUTOEXTEND ON;` picks the file name for you.
4. If space is held by deleted rows, reclaiming it needs a segment reorganization (`ALTER TABLE ... MOVE`, `SHRINK SPACE`), which has its own locking and index rebuild implications.
