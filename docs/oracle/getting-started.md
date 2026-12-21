---
title: Getting started with oracle-dba-toolkit (odt)
description: Install oracle-dba-toolkit without Oracle Client, create a low-privilege odt_monitor user, connect with Easy Connect and run Oracle health checks as text, JSON or an HTML report.
---

# Getting started with oracle-dba-toolkit

oracle-dba-toolkit (`odt`) connects to Oracle Database, runs a set of read-only diagnostic queries and prints the result. It uses [python-oracledb](https://python-oracledb.readthedocs.io/) in thin mode, so no Oracle Client or Instant Client is needed. The queries use only views and syntax available since Oracle 12.1, the oldest release that thin mode supports; the tool is tested on Oracle 23ai/26ai Free.

## 1. Install

```bash
pip install oracle-dba-toolkit
odt --version
```

Python 3.10 or later is required.

## 2. Create a monitoring user

Run as a DBA in the PDB (or non-CDB) you want to monitor:

```sql
CREATE USER odt_monitor IDENTIFIED BY "change_me";
GRANT CREATE SESSION TO odt_monitor;
GRANT SELECT_CATALOG_ROLE TO odt_monitor;
```

In a CDB, create the user in the PDB you want to monitor. See [Privileges](../privileges.md).

## 3. Connect

```bash
export ODT_DSN=dbhost:1521/ORCLPDB1     # Easy Connect: host:port/service_name
export ODT_USER=odt_monitor
export ODT_PASSWORD=...                 # optional: odt run prompts when it is not set
```

The same values can be given as `--dsn` and `--user`. `--sysdba` connects `AS SYSDBA`.

## 4. Run

```bash
odt list                                     # available checks
odt run                                      # all checks
odt run tablespace_usage blocking_sessions   # only some checks
odt run --format html -o report.html         # standalone HTML report
odt run --format json | jq '.checks[] | select(.rows != [])'
odt run --diagnostics-pack                   # also run the ASH-based check
```

## The Diagnostics Pack switch

`ash_top_waits` reads `V$ACTIVE_SESSION_HISTORY`, which belongs to the Oracle Diagnostics Pack, an extra-cost option of Enterprise Edition that is not available on Standard Edition. The toolkit never queries ASH or AWR views unless you pass `--diagnostics-pack`. Without it the check is reported as skipped.

## Exit codes of `odt run`

| Code | Meaning |
|---|---|
| 0 | every check ran |
| 1 | at least one check failed (for example, missing privilege); the others are still reported |
| 2 | an unknown check name was given, or `--dsn`/`--user` are missing |

## Next steps

- [All Oracle checks](checks/index.md)
- [Alerting with `odt check`](../monitoring.md)
