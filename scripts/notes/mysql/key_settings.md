---
title: MySQL settings to review: memory, durability and logs
nav: Key settings
description: Review the MySQL variables that matter most for memory, durability, redo and binary logs, and see where each value was set with performance_schema.variables_info.
---
## What it measures

The current global value of a short list of variables and where each value comes from. It does not judge them: the right value depends on the server.

## How to read the result

`source` tells you where the value was set:

| Source | Meaning |
|---|---|
| `COMPILED` | built-in default, nobody set it |
| `GLOBAL`, `SERVER`, `EXPLICIT` | an option file |
| `COMMAND_LINE` | an argument of `mysqld`, common in containers |
| `PERSISTED` | `SET PERSIST`, stored in `mysqld-auto.cnf` |
| `DYNAMIC` | changed at runtime |

What to look at first:

- `innodb_buffer_pool_size`: the default is 128 MB, too small for almost any real server.
- `innodb_flush_log_at_trx_commit` and `sync_binlog`: both at `1`, the default, is the durable setting. Any other value can lose the last transactions in a crash.
- `innodb_redo_log_capacity`: replaces `innodb_log_file_size` and `innodb_log_files_in_group` since 8.0.30. When it is set, the other two are ignored.
- `binlog_expire_logs_seconds`: 30 days by default. On a server with many writes the binary logs can take more space than the data.
- `long_query_time`: 10 seconds by default, too high to find most problems. It only matters with `slow_query_log` on.

## Caveats and false positives

- A `DYNAMIC` value may be lost at the next restart. Check that it is also in the option file or was set with `SET PERSIST`.
- With `innodb_dedicated_server=ON`, MySQL sizes the buffer pool and the redo log by itself, so do not expect to see a value set by hand.
- Session values can be different. This list shows only the global ones.

## What to do next

See what has been changed on this server:

```sql
SELECT VARIABLE_NAME, VARIABLE_SOURCE, VARIABLE_PATH, SET_TIME, SET_USER
  FROM performance_schema.variables_info
 WHERE VARIABLE_SOURCE <> 'COMPILED'
 ORDER BY VARIABLE_SOURCE, VARIABLE_NAME;
```

Change one variable at a time, and keep the previous value.
