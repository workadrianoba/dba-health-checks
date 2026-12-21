---
title: PostgreSQL cache hit ratio: query and how to interpret it
nav: Buffer cache hit ratio
description: Calculate the PostgreSQL shared_buffers hit ratio per database from pg_stat_database, and why a low ratio does not always mean disk reads when the OS page cache serves them.
---
## What it measures

For each database, the share of block requests served from `shared_buffers` (`blks_hit`) out of all block requests (`blks_hit + blks_read`), from `pg_stat_database`. The counters accumulate since the last statistics reset, shown in `stats_reset`.

## How to read the result

- `hit_pct` close to 100 means almost every block was already in shared buffers.
- `blks_read` counts blocks PostgreSQL had to ask the operating system for. Those reads may still come from the OS page cache in memory, not from disk. PostgreSQL cannot tell the difference, so a database with a small `shared_buffers` and a large OS cache can show a modest hit ratio with little real disk I/O.
- The value is a long-term average. A ratio that was 99.9% for months does not move much after one bad hour; compare two samples of `blks_hit` and `blks_read` to see the current rate.

## Caveats and false positives

- The rows are sorted lowest first, and the monitoring rule takes the lowest value across all databases. A database that has read only a few blocks since the last reset, such as a rarely used one, can have a low ratio that does not matter. Rows with no block requests at all are filtered out.
- After a restart following a clean shutdown the counters are kept. After a crash, an immediate shutdown or a restore from a base backup they are reset, and the ratio starts low while the cache warms up.
- A large sequential scan, `pg_dump` or `VACUUM` reads many blocks once and lowers the ratio without any change in the steady workload.

## What to do next

1. Check whether reads actually hit disk: OS tools (`iostat`, `vmstat`) and, with `track_io_timing = on`, the `blk_read_time` column in `pg_stat_database` or `EXPLAIN (ANALYZE, BUFFERS)` on suspect queries.
2. Find the queries that read the most blocks with [top queries](top_queries.md) (`shared_blks_read`). A missing index often explains a low ratio better than a small cache.
3. If the working set really does not fit, review `shared_buffers` together with the memory left for the OS cache and `work_mem` (which applies per sort or hash operation, so several times per query). Changing `shared_buffers` needs a restart.
