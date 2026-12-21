---
title: PostgreSQL replication lag: check standbys from the primary
nav: Replication
description: Check PostgreSQL streaming replication lag from the primary with pg_stat_replication (write, flush and replay lag plus bytes behind), and the cases where the view hides a problem.
---
## What it measures

One row per WAL sender on this server, from `pg_stat_replication`: the standby's `application_name` and address, its `state`, whether it is synchronous (`sync_state`), the three lag times and how many bytes of WAL it still has to replay (`replay_behind`). The result is empty when no standby is connected.

## How to read the result

- `state = streaming` is normal. `catchup` means the standby is still catching up after connecting.
- `write_lag`, `flush_lag` and `replay_lag` are the time between the primary flushing WAL locally and the standby reporting that it wrote, flushed and replayed it. `replay_lag` is roughly how stale reads on the standby are.
- `replay_behind` is `pg_current_wal_lsn() - replay_lsn` in bytes. It is shown only on a primary; on a cascading standby it is empty because `pg_current_wal_lsn()` cannot be used during recovery.
- `sync_state = sync` means commits on the primary wait for this standby. A slow synchronous standby slows down every write on the primary.

## Caveats and false positives

- When a standby has caught up and there is no more WAL activity, the lag columns show the last measured value for a short time and then become NULL. On an idle system, NULL lag is normal.
- Only connected standbys appear. A standby that disconnected disappears from the view, and the monitoring rule then reads "no standbys", which is OK. Monitor the standby itself, or the replication slots on the primary.
- A standby configured with `recovery_min_apply_delay` replays late on purpose.
- Only directly connected standbys are listed; downstream standbys of a cascading standby are visible only on that standby.

## What to do next

1. Check replication slots: an inactive slot keeps WAL on the primary until the standby comes back, which can fill the disk.

    ```sql
    SELECT slot_name, slot_type, active,
           pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained
      FROM pg_replication_slots;
    ```

2. If `write_lag` is high, look at the network. If `replay_lag` is high while `flush_lag` is low, the standby is slow to apply WAL or is pausing replay to avoid canceling queries (`max_standby_streaming_delay`).
3. On the standby, `pg_stat_wal_receiver` and `pg_last_xact_replay_timestamp()` show the other side.
