---
title: PostgreSQL and Oracle monitoring with Nagios, Icinga, Zabbix and GitHub Actions
description: Use pghc check and odt check as Nagios-compatible plugins: default thresholds, perfdata, exit codes 0-3, Nagios/Icinga/Zabbix configuration and the PostgreSQL health check GitHub Action.
---

# Monitoring with `pghc check` and `odt check`

Both tools have a `check` command that runs a fixed set of checks, compares each with a WARNING and a CRITICAL threshold and prints the result in the Nagios plugin format: one status line with perfdata, then one line per problem naming the object (database, session, table, tablespace) so the person on call knows where to look. Query text is never printed in `pghc check` output.

## Exit codes

| Code | State | When |
|---|---|---|
| 0 | OK | every rule is below its thresholds |
| 1 | WARNING | at least one WARNING and no CRITICAL |
| 2 | CRITICAL | at least one CRITICAL |
| 3 | UNKNOWN | a check failed (privilege, timeout) and nothing is WARNING or CRITICAL; connection failure; bad arguments or an unknown name in `--threshold`/`--exclude` |

A value at or above WARN is a warning, at or above CRIT is critical. The one exception is PostgreSQL `cache_hit_ratio`, where lower is worse: WARNING at or below 90%, CRITICAL at or below 80%.

## Options (both tools)

- `--threshold NAME=WARN:CRIT` overrides a default. `--threshold NAME=WARN` alone turns CRITICAL off for that rule. Repeatable.
- `--exclude NAME` skips a rule. Repeatable.
- Perfdata is `name=value;warn;crit`, one entry per rule, with the worst value found (`U` when the check failed, no crit field when CRIT is off).

## PostgreSQL rules

```bash
pghc check -d postgresql://pghc_monitor@dbhost/app
pghc check --threshold idle_in_transaction=60:600 --threshold duplicate_indexes=5 --exclude replication
```

```text
PGHC CRITICAL - 1 critical, 1 warning | connections=12%;80;90 idle_in_transaction=2412s;300;1800 long_running_queries=0s;300;1800 blocking_sessions=0s;60;300 xid_wraparound=4.1%;50;75 dead_tuples=23.5%;20;40 replication=0s;60;300 duplicate_indexes=0;1 cache_hit_ratio=99.2%;90;80
CRITICAL idle_in_transaction: pid 48211 (db app, user app_rw) = 2412s
WARNING dead_tuples: table public.orders = 23.5%
```

| Rule | Value (worst one found) | WARN | CRIT |
|---|---|---|---|
| [`connections`](postgresql/checks/connections.md) | client sessions as % of `max_connections` | 80% | 90% |
| [`idle_in_transaction`](postgresql/checks/idle_in_transaction.md) | longest idle-in-transaction session, seconds | 300s | 1800s |
| [`long_running_queries`](postgresql/checks/long_running_queries.md) | longest active query, seconds | 300s | 1800s |
| [`blocking_sessions`](postgresql/checks/blocking_sessions.md) | longest lock wait, seconds | 60s | 300s |
| [`xid_wraparound`](postgresql/checks/xid_wraparound.md) | highest % of the way to XID wraparound | 50% | 75% |
| [`dead_tuples`](postgresql/checks/dead_tuples.md) | highest dead row % among tables with at least 10,000 dead rows | 20% | 40% |
| [`replication`](postgresql/checks/replication.md) | highest standby `replay_lag`, seconds (no standbys = OK) | 60s | 300s |
| [`duplicate_indexes`](postgresql/checks/duplicate_indexes.md) | number of duplicate index groups | 1 | - |
| [`cache_hit_ratio`](postgresql/checks/cache_hit_ratio.md) | lowest buffer cache hit %, per database | 90% | 80% |

`pghc check` also accepts `-d/--dsn` (or `PGHC_DSN` and the `PG*` variables) and `--statement-timeout` (default `30s`). At most 10 problem lines are printed per rule.

## Oracle rules

`odt check` takes the same connection options and variables as `odt run`, but it never prompts for a password: if `ODT_PASSWORD` is not set it returns UNKNOWN.

```bash
export ODT_DSN=dbhost:1521/ORCLPDB1 ODT_USER=odt_monitor ODT_PASSWORD=...
odt check
odt check --threshold tablespace_usage=90:97 --threshold blocking_sessions=30 --exclude redo_switches
```

```text
ODT CRITICAL - 1 critical, 1 warning | tablespace_usage=96.2%;85;95 fra_usage=41.3%;80;90 blocking_sessions=0s;60;300 long_running_sql=0s;3600;14400 invalid_objects=7;1 redo_switches=3;12;30
CRITICAL tablespace_usage: tablespace APP_DATA 96.2% used (30780 of 32000 MB)
WARNING invalid_objects: 7 invalid objects: APP 5, REPORTS 2
```

| Rule | Value compared | WARN | CRIT |
|---|---|---|---|
| [`tablespace_usage`](oracle/checks/tablespace_usage.md) | highest `used_pct` (TEMPORARY and UNDO excluded) | 85% | 95% |
| [`fra_usage`](oracle/checks/fra_usage.md) | `real_used_pct` (used minus reclaimable); OK when no FRA | 80% | 90% |
| [`blocking_sessions`](oracle/checks/blocking_sessions.md) | longest `seconds_in_wait` of a blocked session | 60s | 300s |
| [`long_running_sql`](oracle/checks/long_running_sql.md) | longest `active_seconds` of a user call | 3600s | 14400s |
| [`invalid_objects`](oracle/checks/invalid_objects.md) | total invalid objects outside Oracle-maintained schemas | 1 | - |
| [`redo_switches`](oracle/checks/redo_switches.md) | most log switches in any hour of the last 24 hours | 12 | 30 |

The other Oracle checks, including `ash_top_waits`, are report-only and are not evaluated.

## Nagios and Icinga 1.x

PostgreSQL, with the password in `~/.pgpass` of the nagios user:

```text
define command {
    command_name    check_pghc
    command_line    /usr/local/bin/pghc check -d "host=$HOSTADDRESS$ dbname=$ARG1$ user=pghc_monitor" $ARG2$
}

define service {
    use                     generic-service
    host_name               db01
    service_description     PostgreSQL health
    check_command           check_pghc!app!--threshold connections=70:85
}
```

Oracle, with the password in a resource macro:

```text
define command {
    command_name  check_oracle_odt
    command_line  /usr/bin/env ODT_PASSWORD='$USER11$' /opt/odt/bin/odt check --dsn '$ARG1$' --user odt_monitor $ARG2$
}

define service {
    use                  generic-service
    host_name            dbhost
    service_description  Oracle health
    check_command        check_oracle_odt!dbhost:1521/ORCLPDB1!--threshold tablespace_usage=90:97
    check_interval       5
}
```

## Icinga 2

```text
object CheckCommand "odt" {
  command = [ "/opt/odt/bin/odt", "check" ]
  arguments = {
    "--dsn" = "$odt_dsn$"
    "--user" = "$odt_user$"
    "--threshold" = { value = "$odt_thresholds$"; repeat_key = true }
    "--exclude" = { value = "$odt_exclude$"; repeat_key = true }
  }
  env = { "ODT_PASSWORD" = "$odt_password$" }
}
```

## Zabbix

PostgreSQL (`zabbix_agentd.d/pghc.conf`), one item for the state and one for the status line:

```text
# returns 0/1/2/3; trigger on last() > 0 (or >= 2 for critical only)
UserParameter=pghc.state[*],pghc check -d "host=$1 dbname=$2 user=pghc_monitor" >/dev/null; echo $?
# first line (status + perfdata) as text, for the problem description
UserParameter=pghc.status[*],pghc check -d "host=$1 dbname=$2 user=pghc_monitor" | head -n 1
```

Oracle, with the password in a file readable only by the `zabbix` user:

```text
# /etc/zabbix/zabbix_agent2.d/odt.conf
UserParameter=odt.check[*],ODT_PASSWORD="$(cat /etc/zabbix/odt.pw)" /opt/odt/bin/odt check --dsn "$1" --user odt_monitor
```

Create an item `odt.check[dbhost:1521/ORCLPDB1]` of type text and a trigger on the status, for example `find(/dbhost/odt.check[dbhost:1521/ORCLPDB1],,"like","ODT CRITICAL")=1`. Dependent items with a regular-expression preprocessing step can extract single perfdata values such as `tablespace_usage=([0-9.]+)` for graphs.

Set the agent `Timeout` longer than the slowest check. For `pghc`, the default `--statement-timeout` is 30 s per check.

## GitHub Actions (PostgreSQL)

The [PostgreSQL health check](https://github.com/marketplace/actions/postgresql-health-check) action runs `pghc check` from a workflow and fails the job when the database has problems. Typical uses are a scheduled workflow that checks a staging or production database every hour, or a check after migrations in CI.

```yaml
name: database health

on:
  schedule:
    - cron: "0 * * * *"
  workflow_dispatch:

jobs:
  health:
    runs-on: ubuntu-latest   # or a self-hosted runner that can reach the database
    steps:
      - uses: workadrianoba/pg-health-check-action@v1
        with:
          dsn: ${{ secrets.PG_HEALTH_DSN }}
          fail-on: critical
          thresholds: |
            idle_in_transaction=60:600
            dead_tuples=30:60
          exclude: cache_hit_ratio
```

| Input | Default | Description |
|---|---|---|
| `dsn` | (required) | libpq connection URI. Keep it in a secret. |
| `thresholds` | | One `NAME=WARN[:CRIT]` per line, overriding the defaults |
| `exclude` | | Checks to skip, separated by spaces, commas or new lines |
| `fail-on` | `warning` | `warning` (fails on WARNING, CRITICAL or UNKNOWN), `critical` (CRITICAL or UNKNOWN) or `never` |
| `report` | `true` | Build the HTML report and upload it as the `pg-health-report` artifact |
| `version` | `0.2.0` | pg-health-check version from PyPI, or `latest` |
| `python-version` | `3.12` | Python used to run the tool |

Outputs: `state` (`OK`, `WARNING`, `CRITICAL` or `UNKNOWN`), `exit-code` (`0` to `3`) and `report-path`. The job summary shows the result. A connection failure is UNKNOWN and fails the job with both `fail-on: warning` and `fail-on: critical`.

The runner must reach the database. For a database in a private network, use a self-hosted runner inside that network instead of opening the database to GitHub-hosted runners.
