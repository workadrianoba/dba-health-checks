---
title: Getting started with mysql-health-check (myhc)
description: Install mysql-health-check, create a least-privilege MySQL account, connect with a DSN and run health checks for MySQL 8.0 and 8.4 as text, JSON or an HTML report.
---

# Getting started with mysql-health-check

mysql-health-check (`myhc`) connects to MySQL, runs a set of read-only diagnostic queries and prints the result. It is tested on MySQL 8.0 and 8.4. MariaDB is not supported.

## 1. Install

```bash
pip install mysql-health-check
myhc --version
```

Python 3.10 or later is required. The driver is PyMySQL, so no MySQL client library is needed.

## 2. Create a monitoring account

```sql
CREATE USER 'myhc_monitor'@'%' IDENTIFIED BY 'change_me' WITH MAX_USER_CONNECTIONS 3;
GRANT PROCESS, REFERENCES ON *.* TO 'myhc_monitor'@'%';
GRANT SELECT ON performance_schema.* TO 'myhc_monitor'@'%';
GRANT SELECT ON sys.* TO 'myhc_monitor'@'%';
```

Replace `%` with the address of the monitoring host when you can. [Privileges](../privileges.md) explains each grant.

## 3. Connect

```bash
export MYHC_PASSWORD='...'
myhc run -d mysql://myhc_monitor@dbhost:3306/
export MYHC_DSN=mysql://myhc_monitor@dbhost:3306/      # or set it once
```

The checks cover the whole server, so the DSN does not need a database. For TLS, add options to the DSN, for example `?ssl_ca=/etc/mysql/ca.pem&ssl_verify_identity=true`.

## 4. Run

```bash
myhc list                                  # available checks
myhc run                                   # all checks, text output
myhc run lock_waits idle_in_transaction    # only some checks
myhc run --format html -o report.html      # standalone HTML report
myhc run --format json | jq '.checks[] | select(.rows != [])'
myhc run --statement-timeout 10000         # per-check timeout in ms (default 30000)
myhc run --fresh-stats                     # current table sizes and AUTO_INCREMENT values
```

What the session does:

- sets `SESSION TRANSACTION READ ONLY`, so writes and DDL fail with error 1792;
- sets `max_execution_time` (30 s by default) so a slow check cannot run for long;
- masks passwords in query text, so reports can be shared.

## Exit codes of `myhc run`

| Code | Meaning |
|---|---|
| 0 | every check ran |
| 1 | at least one check failed (privilege, timeout); the others are still reported |
| 2 | connection failed, or an unknown check name was given |

A check that needs `performance_schema` or `sys` is skipped when it is not available, and does not count as a failure.

## Next steps

- [All MySQL checks](checks/index.md)
- [Alerting with `myhc check`](../monitoring.md)
