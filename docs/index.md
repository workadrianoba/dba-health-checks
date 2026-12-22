---
title: DBA Health Checks for PostgreSQL, Oracle and MySQL
description: Reference pages for read-only PostgreSQL, Oracle and MySQL health checks. The exact SQL behind each check, how to read the result, caveats, and monitoring thresholds for Nagios, Icinga and Zabbix.
---

# DBA Health Checks

This site documents three open-source command-line tools that run read-only diagnostic queries against a database and print a report as text, JSON or a standalone HTML page:

| Tool | Database | Command | Checks |
|---|---|---|---|
| [pg-health-check](https://github.com/workadrianoba/pg-health-check) | PostgreSQL | `pghc` | [15 checks](postgresql/checks/index.md) |
| [oracle-dba-toolkit](https://github.com/workadrianoba/oracle-dba-toolkit) | Oracle Database | `odt` | [12 checks](oracle/checks/index.md) |
| [mysql-health-check](https://github.com/workadrianoba/mysql-health-check) | MySQL 8.0 and 8.4 | `myhc` | [17 checks](mysql/checks/index.md) |

Each check is a plain `.sql` file in the tool's repository. Every check page on this site shows that file as it ships, explains what the numbers mean, lists the cases where the result misleads, and says what to do next. You can copy the query into `psql`, SQL*Plus or the `mysql` client without installing anything.

The tools also have a `check` mode that compares a subset of the checks with thresholds and prints Nagios plugin output with exit codes 0 to 3, for Nagios, Icinga, Zabbix or a CI job. See [Monitoring](monitoring.md).

## Install

The tools need Python 3.10 or later.

```bash
pip install pg-health-check       # PostgreSQL, uses psycopg 3
pip install oracle-dba-toolkit    # Oracle, uses python-oracledb in thin mode (no Oracle Client)
pip install mysql-health-check    # MySQL, uses PyMySQL
```

Then follow [Getting started with pg-health-check](postgresql/getting-started.md), [oracle-dba-toolkit](oracle/getting-started.md) or [mysql-health-check](mysql/getting-started.md).

## Common questions answered here

PostgreSQL:

- [Sessions idle in transaction: how to find and fix them](postgresql/checks/idle_in_transaction.md)
- [Which session is blocking the others](postgresql/checks/blocking_sessions.md)
- [Find unused indexes](postgresql/checks/unused_indexes.md) and [duplicate indexes](postgresql/checks/duplicate_indexes.md)
- [How close is each database to transaction ID wraparound](postgresql/checks/xid_wraparound.md)
- [Which tables need vacuum](postgresql/checks/dead_tuples.md)
- [Which queries use the most time](postgresql/checks/top_queries.md)

Oracle:

- [Tablespace usage including autoextend](oracle/checks/tablespace_usage.md)
- [Blocking sessions query](oracle/checks/blocking_sessions.md)
- [Who is using TEMP](oracle/checks/temp_usage.md)
- [Fast Recovery Area usage](oracle/checks/fra_usage.md)
- [Invalid objects and how to recompile them](oracle/checks/invalid_objects.md)
- [Stale optimizer statistics](oracle/checks/stale_statistics.md)

MySQL:

- [Which connection is blocking the others](mysql/checks/lock_waits.md)
- [Transactions left open by sleeping connections](mysql/checks/idle_in_transaction.md)
- [Find redundant indexes](mysql/checks/redundant_indexes.md) and [unused indexes](mysql/checks/unused_indexes.md)
- [Tables without a primary key](mysql/checks/tables_without_primary_key.md)
- [AUTO_INCREMENT columns near their limit](mysql/checks/auto_increment_exhaustion.md)
- [Most expensive queries without the slow query log](mysql/checks/top_queries.md)

## Safety

- pg-health-check sets `default_transaction_read_only = on` in its session and a `statement_timeout` per check (30 s by default).
- oracle-dba-toolkit runs only `SELECT` statements on `DBA_*` and `V$` views. Checks that read Active Session History are skipped unless you pass `--diagnostics-pack`, because those views need an extra-cost Oracle license.
- mysql-health-check runs in a `READ ONLY` session with a `max_execution_time` per check (30 s by default).
- All three tools work with a low-privilege monitoring account. See [Privileges](privileges.md).
- In all of them, one check failing (for example, on a missing privilege) does not stop the rest of the report.
