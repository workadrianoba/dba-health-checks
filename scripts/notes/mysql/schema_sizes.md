---
title: MySQL database size: size of every schema
nav: Schema sizes
description: Get the size of every MySQL database (schema) with data and index size from information_schema.TABLES, and why it differs from the size on disk.
---
## What it measures

Data and index size added up per schema, without the system schemas, largest first. In MySQL, schema and database are the same thing.

## How to read the result

- `data` includes the clustered index, because InnoDB stores the rows inside the primary key. `indexes` holds only the secondary indexes.
- `indexes` larger than `data` is a reason to look at [redundant](redundant_indexes.md) and [unused](unused_indexes.md) indexes.

## Caveats and false positives

- The sizes come from statistics that MySQL caches for `information_schema_stats_expiry` seconds (24 hours by default). Use `--fresh-stats` for current values.
- They do not include free space inside the files, binary logs, undo, redo or temporary files, so the total is smaller than the data directory.
- You see only the tables on which the account has some privilege. See [Privileges](../../privileges.md).

## What to do next

- Record the values regularly, for example with `myhc run schema_sizes --format json`, and use the growth to plan disk space.
- Go to [largest tables](largest_tables.md) for the detail.
- If the disk is full and the schemas are small, check the binary logs with `SHOW BINARY LOGS` and the retention in `binlog_expire_logs_seconds`.
