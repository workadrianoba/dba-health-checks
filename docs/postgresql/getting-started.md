---
title: Getting started with pg-health-check (pghc)
description: Install pg-health-check, create a pg_monitor role, connect with a libpq URI or PG variables and run PostgreSQL health checks as text, JSON or an HTML report.
---

# Getting started with pg-health-check

pg-health-check (`pghc`) connects to PostgreSQL, runs a set of read-only diagnostic queries and prints the result. It is tested on PostgreSQL 13 and 17.

## 1. Install

```bash
pip install pg-health-check
pghc --version
```

Python 3.10 or later is required. The only dependency is `psycopg` 3 (binary build).

## 2. Create a monitoring role

The tool needs only the built-in `pg_monitor` role, not a superuser:

```sql
CREATE ROLE pghc_monitor LOGIN PASSWORD 'change_me';
GRANT pg_monitor TO pghc_monitor;
```

See [Privileges](../privileges.md) for what `pg_monitor` covers.

## 3. Connect

`pghc` uses standard libpq connection handling. Any of these works:

```bash
pghc run -d postgresql://pghc_monitor@dbhost:5432/app      # URI, password from ~/.pgpass or PGPASSWORD
pghc run -d "host=dbhost dbname=app user=pghc_monitor"      # keyword/value string
export PGHC_DSN=postgresql://pghc_monitor@dbhost/app        # or set it once
PGHOST=dbhost PGUSER=pghc_monitor PGDATABASE=app pghc run   # or the PG* variables
```

Some checks look only at the database you connect to (`dead_tuples`, `unused_indexes`, `duplicate_indexes`, `largest_tables`); the others cover the whole cluster. Connect to the application database, not `postgres`, to see its tables and indexes.

## 4. Run

```bash
pghc list                                          # available checks
pghc run                                           # all checks, text output
pghc run idle_in_transaction blocking_sessions     # only some checks
pghc run --format html -o report.html              # standalone HTML report
pghc run --format json | jq '.checks[] | select(.rows != [])'
pghc run --statement-timeout 10s                   # per-check timeout (default 30s)
```

What the session does:

- sets `default_transaction_read_only = on`;
- sets `statement_timeout` (30 s by default) so a slow check cannot run for long;
- connects with `application_name = pg-health-check`, so you can spot it in `pg_stat_activity`;
- masks passwords typed in `CREATE/ALTER ROLE ... PASSWORD '...'` in query text, so reports can be shared.

## Exit codes of `pghc run`

| Code | Meaning |
|---|---|
| 0 | every check ran |
| 1 | at least one check failed (privilege, timeout); the others are still reported |
| 2 | connection failed, or an unknown check name was given |

A check whose extension is missing (`top_queries` without `pg_stat_statements`) is skipped and does not count as a failure.

## Next steps

- [All PostgreSQL checks](checks/index.md)
- [Alerting with `pghc check`](../monitoring.md)
