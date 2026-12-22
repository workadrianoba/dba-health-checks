---
title: InnoDB buffer pool hit ratio: how to calculate and read it
nav: Buffer pool hit ratio
description: Calculate the InnoDB buffer pool hit ratio in MySQL from Innodb_buffer_pool_reads and read_requests, and learn when a low or a high value misleads.
---
## What it measures

The share of InnoDB logical page reads found in the buffer pool. `Innodb_buffer_pool_read_requests` counts the logical reads, and `Innodb_buffer_pool_reads` counts the ones that had to read the page from the data files.

## How to read the result

- `hit_pct` is the ratio since server start. Lower is worse, so the monitoring rule is inverted.
- `disk_reads` matters more than the percentage. On a busy server, 99% can still mean thousands of reads per second.
- `uptime_seconds` tells you how much history the ratio covers.

## Caveats and false positives

- The counters are cumulative. After weeks of uptime a problem from today barely moves the ratio, and soon after a restart it is low because the pool is still filling.
- A miss is not always a disk read. With `innodb_flush_method=fsync` the page can come from the operating system cache. With `O_DIRECT` that cache is bypassed for data files. The default on Linux is `fsync` in 8.0 and `O_DIRECT` in 8.4, where supported.
- A high ratio does not mean that queries are efficient. A bad plan that scans the same cached pages over and over gives an excellent ratio.

## What to do next

1. Measure the present, not the average: run this twice, a minute apart, and subtract.

    ```sql
    SELECT VARIABLE_NAME, VARIABLE_VALUE
      FROM performance_schema.global_status
     WHERE VARIABLE_NAME IN ('Innodb_buffer_pool_reads', 'Innodb_buffer_pool_read_requests');
    ```

2. If the misses are high now, look first for statements that read too many rows in [top queries](top_queries.md).
3. Then consider a larger `innodb_buffer_pool_size`. It can be changed online, but leave memory for the connections and the operating system. See [buffer pool usage](buffer_pool_usage.md).
