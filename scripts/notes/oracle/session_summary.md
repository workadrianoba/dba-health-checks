---
title: Oracle session count by user and status
nav: Session summary
description: Count Oracle user sessions by username and status (ACTIVE, INACTIVE, KILLED) from V$SESSION and compare them with the SESSIONS and PROCESSES limits.
---
## What it measures

User sessions in `V$SESSION` (`TYPE = 'USER'`) grouped by username and status, largest groups first. Background processes are not counted.

It answers "who is connected and how many are doing something", which is the first question when connections run out (`ORA-00018: maximum number of sessions exceeded`, `ORA-00020: maximum number of processes exceeded`) or when an application opens more connections than expected.

## How to read the result

- `ACTIVE` sessions are inside a call now. Compare their number with the CPU count: many more active sessions than cores means sessions are queuing for CPU or waiting on something.
- `INACTIVE` sessions are connected and idle. Many of them for one user usually mean a large connection pool.
- `KILLED` sessions were killed but are still cleaning up, for example rolling back a large transaction.
- `(none)` is a user session without a username, which is rare in this view.

## Caveats and false positives

- In a CDB, `V$SESSION` queried from a PDB shows the sessions of that PDB. Limits such as `PROCESSES` apply to the whole instance.
- Connection pools keep idle sessions open on purpose. A large `INACTIVE` count is a sizing question, not an error.

## What to do next

1. Compare with the limits and the high-water marks since startup:

    ```sql
    SELECT resource_name, current_utilization, max_utilization, limit_value
      FROM v$resource_limit
     WHERE resource_name IN ('sessions', 'processes');
    ```

2. Break down one user by machine and program to find which application server holds the sessions:

    ```sql
    SELECT machine, program, status, COUNT(*)
      FROM v$session
     WHERE username = 'APP'
     GROUP BY machine, program, status
     ORDER BY 4 DESC;
    ```

3. For many idle sessions, reduce the pool size in the application. For a hard limit, raising `PROCESSES` needs an instance restart.
