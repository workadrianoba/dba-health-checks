---
title: Find the largest tables in MySQL
nav: Largest tables
description: List the largest MySQL tables with data, index and free space from information_schema, and when OPTIMIZE TABLE really gives space back.
---
## What it measures

The 15 largest tables outside the system schemas, split into data, secondary indexes and free space.

## How to read the result

- `data` is the clustered index, which means the rows themselves. `indexes` is the secondary indexes.
- `data_free` is space allocated and not in use.
- `est_rows` is an estimate for InnoDB and can be far from the real count. Use `COUNT(*)` when you need the exact number.

## Caveats and false positives

- Sizes are cached for `information_schema_stats_expiry` seconds (24 hours by default). Use `--fresh-stats` for current values.
- `data_free` is only about the table when it has its own file (`innodb_file_per_table`, the default). For a table in a shared tablespace it shows the free space of the whole tablespace.
- Deleting rows does not shrink the file. The space stays inside it and is used by future inserts.

## What to do next

1. Compare with the size of the files, which needs the `PROCESS` privilege:

    ```sql
    SELECT NAME, FORMAT_BYTES(FILE_SIZE) AS file_size, FORMAT_BYTES(ALLOCATED_SIZE) AS allocated
      FROM information_schema.INNODB_TABLESPACES
     ORDER BY FILE_SIZE DESC
     LIMIT 15;
    ```

2. `OPTIMIZE TABLE` rebuilds an InnoDB table and returns the free space. It needs room for a full copy while it runs, so it cannot save a disk that is already full. It is only worth it when the table will not grow back.
3. For log or history tables, define a retention. With range partitions by date, `DROP PARTITION` removes a month at once, without a long `DELETE`.
