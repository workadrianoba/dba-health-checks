---
title: Least-privilege monitoring users for PostgreSQL, Oracle and MySQL
description: Create a read-only monitoring role for PostgreSQL with pg_monitor, an Oracle user with SELECT_CATALOG_ROLE and a MySQL account with PROCESS, and what each one can and cannot see.
---

# Privileges

None of the tools needs a superuser or DBA account. Use a dedicated monitoring login so the checks run with the least privileges and show up clearly in session lists.

## PostgreSQL: `pg_monitor`

```sql
CREATE ROLE pghc_monitor LOGIN PASSWORD 'change_me';
GRANT pg_monitor TO pghc_monitor;
```

The same script is [`monitoring_role.sql`](https://github.com/workadrianoba/pg-health-check/blob/main/monitoring_role.sql) in the repository. `pg_monitor` (PostgreSQL 10 and later) includes `pg_read_all_settings`, `pg_read_all_stats` and `pg_stat_scan_tables`. With it the role can:

- see the query text, state and wait events of every session in `pg_stat_activity` (without it, other users' rows show `<insufficient privilege>`);
- read `pg_stat_statements` query text for all users;
- read all settings in `pg_settings`;
- call `pg_database_size` on every database.

It does not grant access to table data, and it cannot cancel or terminate sessions. Ending a session needs superuser, membership in the session's role or the `pg_signal_backend` role.

You also need a `pg_hba.conf` entry that lets the role connect from the monitoring host. To use `top_queries`, `pg_stat_statements` must be loaded and created in the database you connect to.

## Oracle: `SELECT_CATALOG_ROLE`

```sql
CREATE USER odt_monitor IDENTIFIED BY "change_me";
GRANT CREATE SESSION TO odt_monitor;
GRANT SELECT_CATALOG_ROLE TO odt_monitor;
```

The same script is [`monitoring_user.sql`](https://github.com/workadrianoba/oracle-dba-toolkit/blob/main/monitoring_user.sql) in the repository. Run it as a DBA in the PDB (or non-CDB) you want to monitor; in a CDB, create the user in that PDB.

`SELECT_CATALOG_ROLE` gives read access to the data dictionary views (`DBA_*`) and the dynamic performance views (`V$`). It does not give access to application tables, and it does not allow `ALTER SYSTEM KILL SESSION` or any other change.

A check that hits a missing privilege fails with an Oracle error (for example `ORA-00942: table or view does not exist`) and the rest of the report still runs.

`--sysdba` exists for cases where you have no other account, but a dedicated low-privilege user is the better choice for scheduled runs and monitoring.

## MySQL: `PROCESS`, `REFERENCES` and two schemas

```sql
CREATE USER 'myhc_monitor'@'%' IDENTIFIED BY 'change_me' WITH MAX_USER_CONNECTIONS 3;
GRANT PROCESS, REFERENCES ON *.* TO 'myhc_monitor'@'%';
GRANT SELECT ON performance_schema.* TO 'myhc_monitor'@'%';
GRANT SELECT ON sys.* TO 'myhc_monitor'@'%';
```

The same script is [`monitoring_user.sql`](https://github.com/workadrianoba/mysql-health-check/blob/main/monitoring_user.sql) in the repository.

- `PROCESS` shows the connections of other accounts and the InnoDB transactions. Without it `long_running_queries` sees only its own connection and gives no error, while `idle_in_transaction` and `lock_waits` fail.
- `SELECT` on `performance_schema` and `sys` covers status, variables, locks, replication, digests and the index views.
- `REFERENCES` makes tables and columns visible in `information_schema` without giving read access to the rows. Grant it per schema (`ON app.*`) to limit what is checked.

The account cannot read application rows and cannot end the sessions of other accounts, which needs `CONNECTION_ADMIN`. Statement samples in `performance_schema` can contain literal values, so treat the account as sensitive.

## Storing the password

- PostgreSQL: use `~/.pgpass` (mode `0600`) of the operating system user that runs `pghc`, or `PGPASSWORD`. Avoid putting the password in the DSN on the command line, where other local users can see it in the process list.
- Oracle: `odt run` reads `ODT_PASSWORD` or prompts. `odt check` never prompts, so set `ODT_PASSWORD` in the monitoring system (a Nagios resource macro, an Icinga 2 `env`, a file readable only by the Zabbix user).
- MySQL: set `MYHC_PASSWORD` the same way. `myhc` never prompts. Avoid the password in the DSN on the command line.
