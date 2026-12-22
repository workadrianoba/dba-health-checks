---
title: Find unused indexes in MySQL
nav: Unused indexes
description: Find MySQL indexes with no recorded use since server start with performance_schema, and test the removal safely with an invisible index before you drop it.
---
## What it measures

Non-unique secondary indexes with no I/O recorded in `performance_schema.table_io_waits_summary_by_index_usage` since the server started. Every index takes space and has to be maintained on writes, so one that nobody reads is pure cost.

## How to read the result

- `server_started` is the most important column. It tells you how long the evidence covers. A list taken two days after a restart does not include the monthly closing.
- At most 50 indexes are listed.

## Caveats and false positives

- The counters are local to this server. An index unused on the source may serve every report on a replica. Run the check on both.
- They reset at restart and when the table is truncated.
- Only tables opened since the server started are listed.
- An index that supports a foreign key is needed even if no query reads it. MySQL refuses to drop the last one that supports the constraint (error 1553).
- Unique indexes are left out, because they enforce a rule even when no query reads them.

## What to do next

1. Make the index invisible. The optimizer stops using it, but MySQL keeps it up to date, so you can bring it back at once:

    ```text
    ALTER TABLE app.orders ALTER INDEX idx_orders_status INVISIBLE;
    -- if something gets slow:
    ALTER TABLE app.orders ALTER INDEX idx_orders_status VISIBLE;
    ```

    A query with an index hint (`FORCE INDEX`) that names an invisible index fails with an error.

2. Wait for a full business cycle, including the month end.
3. Drop it with `ALTER TABLE app.orders DROP INDEX idx_orders_status;` and keep the `CREATE INDEX` statement.
