---
title: MySQL AUTO_INCREMENT exhaustion: find columns near the limit
nav: AUTO_INCREMENT exhaustion
description: Find MySQL AUTO_INCREMENT columns close to the maximum of their type before inserts start to fail, and how to change an INT key to BIGINT.
---
## What it measures

How much of the range of its data type each `AUTO_INCREMENT` column has used, from `sys.schema_auto_increment_columns`. When the counter reaches the maximum, it stops there and the next insert fails, normally with error 1062, `Duplicate entry`.

| Type | Signed maximum | Unsigned maximum |
|---|---|---|
| `TINYINT` | 127 | 255 |
| `SMALLINT` | 32,767 | 65,535 |
| `MEDIUMINT` | 8,388,607 | 16,777,215 |
| `INT` | 2,147,483,647 | 4,294,967,295 |

## How to read the result

- `used_pct` compares the next value with `max_value`. This is the value the monitoring rule uses.
- The percentage alone does not tell you the time left. Compare `auto_increment` with the value from a month ago.

## Caveats and false positives

- The next value comes from `information_schema.TABLES`, which MySQL caches for `information_schema_stats_expiry` seconds (24 hours by default). On a table that grows fast, use `--fresh-stats`.
- The counter can be far ahead of the number of rows. Rolled back inserts, `INSERT IGNORE` and `INSERT ... ON DUPLICATE KEY UPDATE` consume values and leave gaps.
- Small lookup tables with `TINYINT` keys can show a high percentage and never grow again.

## What to do next

1. For a signed column, `UNSIGNED` doubles the range. `BIGINT` solves it for good.
2. Changing the type copies the table and blocks writes while it runs:

    ```text
    ALTER TABLE app.events MODIFY id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT;
    ```

    For a large table, use an online schema change tool such as `gh-ost` or `pt-online-schema-change`, or change a replica first and switch over.

3. Foreign key columns that point to it must have the same integer type and sign. Change them in the same plan.
4. Check that the application does not store the id in a 32-bit integer.
