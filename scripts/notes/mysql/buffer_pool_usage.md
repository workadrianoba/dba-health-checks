---
title: InnoDB buffer pool usage: data, dirty and free pages
nav: Buffer pool usage
description: See how the InnoDB buffer pool is used in MySQL, what data, dirty and free pages mean, and when free pages say the pool is larger than needed.
---
## What it measures

The size of the InnoDB buffer pool and what its pages hold: data, modified pages not yet written to the data files (dirty) and free pages.

## How to read the result

- `data_pct` close to 100 is the normal state of a server that has been up for a while. InnoDB fills the pool and evicts old pages when it needs room.
- Many `pages_free` after days of normal load mean that the data in use fits in the pool with room to spare.
- `dirty_pct_of_data` shows how much is waiting to be flushed. It goes up during heavy writes and should come down afterwards.

## Caveats and false positives

- A full buffer pool is not a problem and is not a reason to add memory. The number of misses is: see [buffer pool hit ratio](buffer_pool_hit_ratio.md).
- `pages_data` plus `pages_free` does not add up to `pages_total`. Some pages hold internal structures such as the adaptive hash index.
- Soon after a restart, free pages only mean that the pool has not filled yet.

## What to do next

- If dirty pages stay high, check whether the storage keeps up and whether `innodb_io_capacity` matches it. InnoDB flushes harder as the dirty share approaches `innodb_max_dirty_pages_pct` (90 by default).
- To see which tables occupy the pool, `sys.innodb_buffer_stats_by_table` has the answer, but it reads information about every page and is expensive on a large pool. Do not run it on a busy production server.
