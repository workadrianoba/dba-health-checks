---
title: Oracle Fast Recovery Area usage: check space before the archiver stops
nav: Fast Recovery Area
description: Check Oracle Fast Recovery Area (FRA) usage with V$RECOVERY_FILE_DEST, including reclaimable space, and free it with RMAN before a full FRA stops archiving.
---
## What it measures

The Fast Recovery Area configured with `DB_RECOVERY_FILE_DEST`: its limit (`DB_RECOVERY_FILE_DEST_SIZE`), the space used, the space reclaimable and the number of files, from `V$RECOVERY_FILE_DEST`. The result is empty when no FRA is configured.

The FRA usually holds archived redo logs, RMAN backups, flashback logs and control file autobackups. When it fills up and nothing in it can be deleted, the database cannot archive online redo logs; once all online logs wait for archiving, the database stops processing changes and new connections can fail with `ORA-00257` (archiver error).

## How to read the result

- `used_mb` is the space used by FRA files, `reclaimable_mb` the part that Oracle can delete because the files are obsolete, redundant or otherwise low priority according to the RMAN retention policy.
- `real_used_pct` is `(used - reclaimable) / limit`: what would remain after Oracle deletes everything reclaimable. Oracle deletes reclaimable files automatically when it needs space, so this is the number to watch, and the one the monitoring rule compares.

## Caveats and false positives

- The limit is a quota, not the size of the disk. If the file system or ASM disk group under the FRA has less free space than the quota, the FRA can fill the disk before `real_used_pct` gets high. Check the storage too.
- Archived logs are reclaimable only after they satisfy the retention policy and the archived log deletion policy (for example, backed up a number of times or applied on standby). A deletion policy that is never met keeps them non-reclaimable.
- Guaranteed restore points keep their flashback logs and the archived logs needed for them until you drop the restore point.

## What to do next

1. See what the space is made of:

    ```sql
    SELECT file_type, percent_space_used, percent_space_reclaimable, number_of_files
      FROM v$recovery_area_usage;
    SELECT name, guarantee_flashback_database, time FROM v$restore_point;
    ```

2. In RMAN, make sure backups of archived logs run and remove what is no longer needed:

    ```text
    RMAN> CROSSCHECK ARCHIVELOG ALL;
    RMAN> BACKUP ARCHIVELOG ALL NOT BACKED UP 1 TIMES;
    RMAN> DELETE OBSOLETE;
    ```

3. If the storage has room, raise the quota (no restart needed):

    ```sql
    ALTER SYSTEM SET db_recovery_file_dest_size = 200G SCOPE = BOTH;
    ```

4. Never delete files from the FRA with operating system commands. RMAN does not know about the deletion until you run `CROSSCHECK` and `DELETE EXPIRED`.
