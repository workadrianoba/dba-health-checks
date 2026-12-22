---
title: MySQL Threads_running: how many queries run right now
nav: Threads running
description: Read Threads_running in MySQL, tell a short spike from saturation, and find what the running threads are doing with performance_schema.processlist.
---
## What it measures

`Threads_running` is the number of threads that are not sleeping, and `Threads_connected` is the number of open connections. The first is a quick indicator of load: a server can have a thousand connections and only three threads running.

## How to read the result

- A value that stays well above the number of CPUs usually means that statements are waiting, for CPU, for disk or for locks.
- The value includes the connection that runs this query, so it is never 0.

## Caveats and false positives

- It is one sample. A single high value can be a burst that ends in milliseconds. In monitoring, alert after several consecutive samples.
- Threads waiting for a lock count as running. A single blocked row can raise this number while the CPU is idle.
- The default thresholds (50 and 100) are fixed counts and do not know the size of your server. Set them from its normal peak.

## What to do next

1. See what the threads are doing:

    ```sql
    SELECT STATE, COUNT(*) AS n, MAX(TIME) AS max_seconds
      FROM performance_schema.processlist
     WHERE COMMAND <> 'Sleep'
     GROUP BY STATE
     ORDER BY n DESC;
    ```

2. If many wait for locks, go to [lock waits](lock_waits.md).
3. If they are executing, look at [long-running queries](long_running_queries.md) and [top queries](top_queries.md).
