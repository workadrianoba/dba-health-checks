---
title: Find MySQL tables without a primary key
nav: Tables without primary key
description: List MySQL tables that have no primary key, why InnoDB and row-based replication suffer from it, and how to add one, including invisible primary keys.
---
## What it measures

Base tables outside the system schemas with no `PRIMARY KEY` constraint.

InnoDB stores each table ordered by its clustered index. Without a primary key it uses the first `UNIQUE` index whose columns are all `NOT NULL`, and without one of those it creates a hidden 6-byte row ID that your queries cannot use.

Why it matters:

- With row-based replication, the replica has to find each changed row. Without a usable key, that can mean a scan.
- Group Replication, and therefore InnoDB Cluster, requires a primary key or an equivalent non-null unique key on every table.
- There is no reliable way to point at one row to fix or delete it.

## How to read the result

`est_rows` is the row estimate from the InnoDB statistics. Start with the large tables that are written often.

## Caveats and false positives

- A table with a `UNIQUE` index on `NOT NULL` columns is listed, but InnoDB already uses that index as the clustered one. It is less urgent.
- Small tables from third-party products, such as CMS plugins, may be out of your control. Raise the threshold to the known number, so that only a new table raises the alert.

## What to do next

1. If a column or a set of columns already identifies the row, make it the primary key.
2. If not, add one. This rebuilds the table, and adding an `AUTO_INCREMENT` column does not allow concurrent writes, so plan a window for a large table:

    ```text
    ALTER TABLE app.audit_log
      ADD COLUMN id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY FIRST;
    ```

    A new visible column breaks `INSERT` statements that do not name their columns. MySQL 8.0.23 and later accept `INVISIBLE` on the column to avoid that.

3. Prevent new cases with `sql_require_primary_key=ON` (8.0.13), or let the server add an invisible key with `sql_generate_invisible_primary_key=ON` (8.0.30).
