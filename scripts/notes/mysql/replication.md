---
title: MySQL replication status and lag from performance_schema
nav: Replication
description: Check MySQL replica channels with SQL, see receiver and applier state, lag and last error, and why a lag of 0 does not prove that a replica is healthy.
---
## What it measures

One row per replication channel on a server that is a replica: the state of the receiver (the thread that fetches transactions from the source), the state of the applier (the threads that execute them), the lag and the last error. It is empty on a server that is not a replica.

## How to read the result

- `receiver_state` and `applier_state` must both be `ON`. `CONNECTING` means that the receiver cannot reach the source or log in to it.
- `lag_seconds` is the age of the oldest transaction being applied, counted from its commit on the original source.
- `last_error` joins the receiver error and the applier error.

## Caveats and false positives

- **A lag of 0 does not prove health.** A stopped applier is not applying anything, so its lag is 0. That is why `myhc check` has a second rule, `replication_stopped`, on the same rows.
- An idle applier also shows 0 when the receiver is behind: the transactions have not arrived yet.
- The lag compares clocks on two servers. If they differ, the difference is added to the lag. Keep both on NTP.
- With `SOURCE_DELAY` configured, the lag can include the intended delay. Raise the threshold on that replica.
- Group Replication channels are not covered.

## What to do next

1. Read the error for each worker, because the summary keeps only one:

    ```sql
    SELECT CHANNEL_NAME, WORKER_ID, SERVICE_STATE, LAST_ERROR_NUMBER, LAST_ERROR_MESSAGE
      FROM performance_schema.replication_applier_status_by_worker
     WHERE LAST_ERROR_NUMBER <> 0;
    ```

2. Fix the cause and then run `START REPLICA`. Skipping a transaction hides the error and leaves the replica different from the source.
3. If the replica is healthy but slow, look for tables [without a primary key](tables_without_primary_key.md). With row-based replication, each changed row on such a table can require a scan.
