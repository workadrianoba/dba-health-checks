---
title: PostgreSQL database size: list all databases by size
nav: Database sizes
description: List every PostgreSQL database by size with pg_database_size, what the number includes, and where to look next when one grows unexpectedly.
---
## What it measures

The on-disk size of every database that accepts connections (`datallowconn`), from `pg_database_size()`, largest first. `template0` does not accept connections and is left out.

Use it to see where the space of a cluster goes and, sampled over time, which database is growing.

## How to read the result

- The size is the total of the database's directory: tables, indexes, TOAST, free space maps and visibility maps.
- It does not include WAL (`pg_wal`), server logs, or the shared catalogs stored in the `global` directory, which belong to the cluster. Disk usage of the data directory is therefore larger than the sum of the databases.

## Caveats and false positives

- `pg_database_size` needs `CONNECT` privilege on the database (granted to `PUBLIC` by default) or the privileges of `pg_read_all_stats`, which `pg_monitor` includes. If `CONNECT` was revoked and the monitoring role lacks `pg_read_all_stats`, the whole check fails with a permission error.
- After large deletes the size does not drop: plain `VACUUM` keeps freed space inside the files for reuse.

## What to do next

1. Connect to the large database and look at its [largest tables](largest_tables.md).
2. If space is lost to bloat, see [dead tuples](dead_tuples.md). Returning space to the operating system needs `VACUUM FULL` (exclusive lock, rewrites the table) or an online tool such as `pg_repack`.
3. If the data directory is much larger than the databases, check `pg_wal`: an inactive replication slot retains WAL until it is dropped (see [replication](replication.md)).
