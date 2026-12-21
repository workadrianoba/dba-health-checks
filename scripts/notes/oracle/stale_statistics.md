---
title: Find stale optimizer statistics in Oracle
nav: Stale optimizer statistics
description: Count Oracle tables with stale or missing optimizer statistics per schema using DBA_TAB_STATISTICS, and gather them with DBMS_STATS GATHER STALE.
---
## What it measures

For each schema outside the Oracle-maintained ones (`DBA_USERS.ORACLE_MAINTAINED = 'N'`), the number of tables whose statistics are stale (`STALE_STATS = 'YES'`), the number never analyzed (`LAST_ANALYZED` empty) and the total number of tables, from `DBA_TAB_STATISTICS`. Only table-level rows are counted (`OBJECT_TYPE = 'TABLE'`), not partitions. Schemas with nothing stale or missing are left out.

The optimizer chooses plans from these statistics. When a table grows or changes a lot after its statistics were gathered, row estimates go wrong and so do join orders and access paths.

## How to read the result

- `stale_tables`: Oracle tracks DML per table and marks statistics stale when the changed rows exceed the table's `STALE_PERCENT` preference, 10% by default.
- `never_analyzed`: tables with no statistics at all. The optimizer then relies on dynamic sampling.
- `total_tables` gives the scale: 3 stale out of 2,000 is different from 3 out of 5.

## Caveats and false positives

- DML counts are kept in memory and written to the dictionary periodically, so `STALE_STATS` can lag behind recent changes. `EXEC DBMS_STATS.FLUSH_DATABASE_MONITORING_INFO;` writes them immediately (needs the privilege to run it).
- Some applications deliberately run without statistics on their tables, or lock them (`STATTYPE_LOCKED` in `DBA_TAB_STATISTICS`), and rely on dynamic sampling, hints or stored outlines. On those systems this check reports what the vendor intended; follow the vendor's guidance before gathering anything.
- The automatic statistics task gathers stale and missing statistics in the maintenance window. A count that is high in the afternoon and gone the next morning is that job doing its work.

## What to do next

1. List the tables:

    ```sql
    SELECT owner, table_name, stale_stats, last_analyzed, stattype_locked
      FROM dba_tab_statistics
     WHERE owner = 'APP' AND object_type = 'TABLE'
       AND (stale_stats = 'YES' OR last_analyzed IS NULL);
    ```

2. Check that the automatic task is enabled:

    ```sql
    SELECT client_name, status FROM dba_autotask_client;
    ```

3. Gather only what is stale or missing in a schema:

    ```sql
    EXEC DBMS_STATS.GATHER_SCHEMA_STATS('APP', options => 'GATHER AUTO');
    ```

    `GATHER AUTO` lets Oracle decide which objects need new statistics (stale and missing ones); `GATHER STALE` only stale ones; `LIST STALE` lists them without gathering. New statistics can change execution plans, so do it in a quiet period on production and keep the previous statistics in mind (`DBMS_STATS.RESTORE_TABLE_STATS`).
