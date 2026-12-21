---
title: Oracle redo log switches per hour
nav: Redo log switches per hour
description: Count Oracle redo log switches per hour over the last 24 hours from V$LOG_HISTORY, spot undersized online redo logs and size them with V$INSTANCE_RECOVERY.
---
## What it measures

The number of log switches in each hour of the last 24 hours, from `V$LOG_HISTORY` (log history kept in the control file), grouped by the hour of `FIRST_TIME`.

Each log switch triggers a checkpoint and, in ARCHIVELOG mode, an archive of the full log. Very frequent switches add I/O, and when the log writer wants to reuse a log that is not yet checkpointed or archived, sessions wait on `log file switch (checkpoint incomplete)` or `log file switch (archiving needed)`.

## How to read the result

- One row per hour that had at least one switch; hours without switches do not appear.
- Short peaks during batch loads are normal. A steady high rate during normal work means the online redo logs are small for the redo volume.
- The check's description uses 4 to 6 switches per hour as a rule of thumb for "undersized". The monitoring rule warns at 12 and is critical at 30 per hour by default.

## Caveats and false positives

- On RAC, `V$LOG_HISTORY` has rows for every redo thread and the query does not group by `THREAD#`, so the counts add up all instances.
- Switches can be forced: `ARCHIVE_LAG_TARGET` switches logs on a timer, and RMAN backups that include archived logs switch the current log. Those switches are not a sizing problem.
- The control file keeps a limited history (`CONTROL_FILE_RECORD_KEEP_TIME`), which is normally much longer than the 24 hours used here.

## What to do next

1. Check the current log groups and their size:

    ```sql
    SELECT group#, thread#, bytes / 1024 / 1024 AS mb, members, status FROM v$log;
    ```

2. With `FAST_START_MTTR_TARGET` set, Oracle suggests a size in `V$INSTANCE_RECOVERY.OPTIMAL_LOGFILE_SIZE` (in MB):

    ```sql
    SELECT optimal_logfile_size FROM v$instance_recovery;
    ```

3. Resize by adding new, larger groups and dropping the old ones once they are `INACTIVE` (and archived):

    ```sql
    ALTER DATABASE ADD LOGFILE GROUP 4 ('/u03/redo/redo04a.log') SIZE 2G;
    ALTER SYSTEM SWITCH LOGFILE;
    ALTER SYSTEM CHECKPOINT;
    ALTER DATABASE DROP LOGFILE GROUP 1;
    ```

    Dropping a log group does not delete the operating system file unless you use Oracle Managed Files. If a standby database uses standby redo logs, resize those too.
