---
title: PostgreSQL transaction ID wraparound: check XID age per database
nav: Transaction ID wraparound
description: Monitor PostgreSQL transaction ID (XID) age with age(datfrozenxid), see how close each database is to wraparound, and find what stops vacuum from freezing old rows.
---
## What it measures

For each database, `age(datfrozenxid)`: how many transaction IDs have been used since the oldest unfrozen XID in that database. The check also shows it as a percentage of 2,147,483,647 (2^31 - 1) and shows the `autovacuum_freeze_max_age` setting next to it.

PostgreSQL transaction IDs are 32-bit and wrap around. To keep old rows visible, vacuum *freezes* them before their XID gets too old. If freezing falls far enough behind, PostgreSQL first warns in the log and finally refuses to start transactions that need a new XID, which stops all writes until the database is vacuumed. The current PostgreSQL documentation puts that stop at fewer than three million transactions left before wraparound.

## How to read the result

- With default settings, autovacuum starts an aggressive (anti-wraparound) vacuum on any table whose `relfrozenxid` age passes `autovacuum_freeze_max_age` (default 200 million), even when autovacuum is otherwise disabled. In a healthy cluster, `xid_age` stays around that value or below, which is under 10% in `pct_to_wraparound`.
- An age far above `autovacuum_freeze_max_age` means anti-wraparound vacuums are not completing for at least one table in that database.
- `template0` and other databases that do not accept connections are listed too; autovacuum handles them.

## Caveats and false positives

- A database's age is the age of its oldest table. One large table that vacuum cannot finish is enough to raise the whole database.
- A high age on a write-heavy cluster is real. What matters is the rate: compare two readings a day apart to see how fast XIDs are consumed.

## What to do next

1. Find the oldest tables in the affected database (query from the PostgreSQL documentation):

    ```sql
    SELECT c.oid::regclass AS table_name,
           greatest(age(c.relfrozenxid), age(t.relfrozenxid)) AS age
      FROM pg_class c
      LEFT JOIN pg_class t ON c.reltoastrelid = t.oid
     WHERE c.relkind IN ('r', 'm')
     ORDER BY 2 DESC
     LIMIT 20;
    ```

2. Find what holds the horizon back. The documentation lists old prepared transactions, long-running transactions and old replication slots:

    ```sql
    SELECT gid, prepared, age(transaction) FROM pg_prepared_xacts ORDER BY 3 DESC;
    SELECT pid, state, age(backend_xid), age(backend_xmin) FROM pg_stat_activity
     WHERE backend_xid IS NOT NULL OR backend_xmin IS NOT NULL ORDER BY 4 DESC NULLS LAST;
    SELECT slot_name, active, age(xmin), age(catalog_xmin) FROM pg_replication_slots;
    ```

3. Once the blocker is gone, vacuum the oldest tables. `VACUUM (FREEZE, VERBOSE) table_name;` freezes all rows it can.
4. Check whether autovacuum keeps up: see [dead tuples](dead_tuples.md) and the autovacuum settings in [key settings](key_settings.md).
