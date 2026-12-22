"""Generate the check pages from the .sql files of the three tools.

Each page is built from three sources:
  - the .sql file of the tool (header comments + query, copied verbatim);
  - the tool's rules.py (default thresholds of `check` mode), imported from the source tree;
  - a hand-written note in scripts/notes/<engine>/<check>.md (front matter + prose sections).

Usage:
    python scripts/gen_pages.py [--pg-repo PATH] [--oracle-repo PATH] [--mysql-repo PATH]

The tool repositories default to sibling folders of this repository (../pg-health-check,
../oracle-dba-toolkit and ../mysql-health-check). The script also rewrites the nav block of mkdocs.yml between the
"# BEGIN generated nav" and "# END generated nav" markers.
"""

import argparse
import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
NOTES = ROOT / "scripts" / "notes"
MKDOCS = ROOT / "mkdocs.yml"

PG_RULE_VALUE = {
    "connections": "client sessions as a percentage of `max_connections`",
    "idle_in_transaction": "longest `idle_for` of a session idle in transaction, in seconds",
    "long_running_queries": "longest `running_for` of an active client query, in seconds",
    "blocking_sessions": "longest `waiting_for` of a blocked session, in seconds",
    "xid_wraparound": "highest `pct_to_wraparound` across databases",
    "dead_tuples": "highest `dead_pct` among the returned tables with at least 10,000 dead rows",
    "replication": "highest `replay_lag` of a connected standby, in seconds (no standbys = OK)",
    "duplicate_indexes": "number of duplicate index groups",
    "cache_hit_ratio": "lowest `hit_pct` across databases",
}
MY_RULE_VALUE = {
    "connections": "`threads_connected` as a percentage of `max_connections`",
    "threads_running": "`threads_running`, including the tool's own connection",
    "long_running_queries": "longest `running_for` of a client command, in seconds",
    "idle_in_transaction": "longest `idle_for` of a connection with an open transaction, in seconds",
    "lock_waits": "longest `waiting_for` of a row lock wait, in seconds",
    "replication": "highest `lag_seconds` over the channels, in seconds (not a replica = OK)",
    "replication_stopped": "number of channels whose receiver or applier is not `ON`",
    "auto_increment_exhaustion": "highest `used_pct` of an `AUTO_INCREMENT` column",
    "tables_without_primary_key": "number of tables without a primary key",
    "redundant_indexes": "number of rows returned (pairs of redundant and dominant index)",
    "buffer_pool_hit_ratio": "`hit_pct` since server start",
}


@dataclass
class Engine:
    key: str          # folder name under docs/ and scripts/notes/
    label: str        # PostgreSQL / Oracle / MySQL
    tool: str         # pghc / odt / myhc
    repo_name: str
    package: str
    meta_extra: str   # header key that marks optional requirements (requires / pack)


PG = Engine("postgresql", "PostgreSQL", "pghc", "pg-health-check", "pg_health_check", "requires")
ORA = Engine("oracle", "Oracle", "odt", "oracle-dba-toolkit", "oracle_dba_toolkit", "pack")
MY = Engine("mysql", "MySQL", "myhc", "mysql-health-check", "mysql_health_check", "requires")


def parse_sql(text: str) -> tuple[dict, str]:
    """Same header rule as the tools: leading '-- key: value' lines before any SQL."""
    meta, body = {}, []
    for line in text.splitlines():
        if line.startswith("-- ") and ":" in line and not body:
            key, _, value = line[3:].partition(":")
            meta[key.strip()] = value.strip()
        else:
            body.append(line)
    return meta, "\n".join(body).strip()


def parse_note(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        sys.exit(f"{path}: missing front matter")
    front = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        front[key.strip()] = value.strip()
    for key in ("title", "nav", "description"):
        if key not in front:
            sys.exit(f"{path}: front matter needs '{key}'")
    return front, m.group(2).strip()


def load_rules(repo: Path, package: str):
    path = repo / "src" / package / "rules.py"
    spec = importlib.util.spec_from_file_location(f"_{package}_rules", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses need the module registered
    spec.loader.exec_module(module)
    return module.RULES


def fmt(value) -> str:
    value = float(value)
    return str(int(value)) if value.is_integer() else str(value)


def yaml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def check_mode_section(engine: Engine, name: str, rules) -> str:
    """Section for the rule named after the check, then one per extra rule on the same rows."""
    extra = [r for r, rule in rules.items() if r != name and getattr(rule, "check", "") == name]
    return "\n\n".join([rule_section(engine, name, rules),
                        *(rule_section(engine, r, rules, extra=True) for r in extra)])


def rule_section(engine: Engine, name: str, rules, extra: bool = False) -> str:
    tool = engine.tool
    if name not in rules:
        return (f"## Check mode\n\n"
                f"This check is report-only: `{tool} check` does not evaluate it and it never "
                f"changes the exit code of `{tool} check`. In `{tool} run` it only adds rows to "
                f"the report.")
    rule = rules[name]
    if engine is not ORA:
        warn, crit = rule.default.warn, rule.default.crit
        unit = rule.unit
        value = (PG_RULE_VALUE if engine is PG else MY_RULE_VALUE)[name]
        lower = rule.lower_is_worse
    else:
        warn, crit, unit, value, lower = rule.warn, rule.crit, rule.unit, rule.description, False
    op = "<=" if lower else ">="
    lines = [
        f"### Second rule: `{name}`" if extra else "## Check mode",
        "",
        f"`{tool} check` also evaluates the rule `{name}` on the same rows." if extra
        else f"`{tool} check` evaluates this check as a monitoring rule.",
        "",
        "| | |",
        "|---|---|",
        f"| Value compared | {value} |",
        f"| WARNING | value {op} {fmt(warn)}{unit} |",
        f"| CRITICAL | " + (f"value {op} {fmt(crit)}{unit}" if crit is not None
                            else "off (this rule only warns)") + " |",
        f"| Perfdata | `{name}=<value>{unit};{fmt(warn)}"
        + (f";{fmt(crit)}" if crit is not None else "") + "` |",
        "",
    ]
    if lower:
        lines += ["Lower is worse for this rule, so the comparison is inverted.", ""]
    if extra:
        return "\n".join(lines + [f"Skip it with `{tool} check --exclude {name}`."])
    if crit is not None:
        examples = [f"{tool} check --threshold {name}={fmt(warn)}:{fmt(crit)}   # NAME=WARN:CRIT",
                    f"{tool} check --threshold {name}={fmt(warn)}   # NAME=WARN alone turns "
                    "CRITICAL off"]
    else:
        examples = [f"{tool} check --threshold {name}={fmt(warn * 10)}   # warn at a higher value",
                    f"{tool} check --threshold {name}={fmt(warn * 10)}:{fmt(warn * 100)}"
                    "   # NAME=WARN:CRIT adds a CRITICAL level"]
    lines += [
        "Override or skip it:",
        "",
        "```bash",
        *examples,
        f"{tool} check --exclude {name}",
        "```",
        "",
        "Exit codes: `0` OK, `1` WARNING, `2` CRITICAL, `3` UNKNOWN (the query failed"
        + (" or was skipped" if engine is MY else "") + ", for "
        "example on a missing privilege, and nothing else is WARNING or CRITICAL). See "
        "[Monitoring](../../monitoring.md) for Nagios, Icinga, Zabbix and GitHub Actions setups.",
    ]
    return "\n".join(lines)


def run_section(engine: Engine, name: str, meta: dict) -> str:
    extra = meta.get(engine.meta_extra)
    if engine is PG:
        lines = [
            "## Run it",
            "",
            "```bash",
            "pip install pg-health-check",
            f"pghc run {name} -d postgresql://pghc_monitor@dbhost/app",
            f"pghc run {name} --format json",
            "```",
            "",
            "Without `-d`, the connection comes from `PGHC_DSN` or the standard libpq variables "
            "(`PGHOST`, `PGUSER`, `PGDATABASE`, `PGPASSWORD`) and `~/.pgpass`. "
            "`pghc run` exits with `1` when a check fails and `2` when the connection fails.",
        ]
        if extra:
            lines += ["", f"The check is skipped, not failed, when the `{extra}` extension is not "
                          "installed in the database you connect to."]
        lines += ["", "To run the query by hand in `psql`, copy it from above and add a "
                      "semicolon."]
    elif engine is MY:
        lines = [
            "## Run it",
            "",
            "```bash",
            "pip install mysql-health-check",
            "export MYHC_PASSWORD='...'",
            f"myhc run {name} -d mysql://myhc_monitor@dbhost:3306/",
            f"myhc run {name} -d mysql://myhc_monitor@dbhost:3306/ --format json",
            "```",
            "",
            "Without `-d`, the connection comes from `MYHC_DSN`. `myhc run` exits with `1` when a "
            "check fails and `2` when the connection fails.",
        ]
        if extra:
            need = {"performance_schema": "`performance_schema` is off",
                    "sys": "the `sys` schema is not available"}
            lines += ["", "`myhc run` skips the check, without counting it as a failure, when "
                      + " or ".join(need[x.strip()] for x in extra.split(",")) + "."]
        lines += ["", "To run the query by hand in the `mysql` client, copy it from above and add "
                      "a semicolon."]
    else:
        lines = [
            "## Run it",
            "",
            "```bash",
            "pip install oracle-dba-toolkit",
            "export ODT_DSN=dbhost:1521/ORCLPDB1 ODT_USER=odt_monitor",
        ]
        if extra == "diagnostics":
            lines += [f"odt run {name} --diagnostics-pack"]
        else:
            lines += [f"odt run {name}", f"odt run {name} --format json"]
        lines += [
            "```",
            "",
            "The password comes from `ODT_PASSWORD` or is prompted. No Oracle Client is needed: "
            "the tool uses python-oracledb in thin mode. `odt run` exits with `1` when a check "
            "fails.",
        ]
        if extra == "diagnostics":
            lines += ["", "Without `--diagnostics-pack` the check is skipped, because "
                          "`v$active_session_history` is part of the Oracle Diagnostics Pack, a "
                          "separately licensed option of Enterprise Edition."]
        lines += ["", "To run the query by hand in SQL*Plus or SQLcl, copy it from above and end "
                      "it with a semicolon."]
    return "\n".join(lines)


def build_page(engine: Engine, name: str, sql_text: str, rules, repo_url: str) -> tuple[str, str]:
    meta, _ = parse_sql(sql_text)
    note_path = NOTES / engine.key / f"{name}.md"
    if not note_path.exists():
        sys.exit(f"missing note: {note_path}")
    front, body = parse_note(note_path)

    sections = re.split(r"\n(?=## )", body)
    first, rest = sections[0], sections[1:]
    source = f"{repo_url}/blob/main/src/{engine.package}/checks/{name}.sql"
    sql_section = "\n".join([
        "## The query",
        "",
        f"This is the file [`{name}.sql`]({source}) as shipped with "
        f"{engine.repo_name}. The comment lines at the top are the header the tool reads "
        f"(title, description" + (f", {engine.meta_extra}" if meta.get(engine.meta_extra) else "")
        + ").",
        "",
        "```sql",
        sql_text.strip(),
        "```",
    ])
    parts = [
        "---",
        f"title: {yaml_str(front['title'])}",
        f"description: {yaml_str(front['description'])}",
        "---",
        "",
        "<!-- Generated by scripts/gen_pages.py from "
        f"{engine.repo_name}/src/{engine.package}/checks/{name}.sql and "
        f"scripts/notes/{engine.key}/{name}.md. Do not edit by hand. -->",
        "",
        f"# {front['title']}",
        "",
        f"Check name: `{name}` · Tool: [{engine.repo_name}]({repo_url}) · "
        f"Summary: {meta.get('description', '')}",
        "",
        first,
        "",
        sql_section,
        "",
        *[s.strip() + "\n" for s in rest],
        check_mode_section(engine, name, rules),
        "",
        run_section(engine, name, meta),
        "",
    ]
    return "\n".join(parts), front["nav"]


def build_index(engine: Engine, entries: list[tuple[str, str, str, bool]]) -> str:
    title = f"{engine.label} health checks"
    lines = [
        "---",
        f"title: {yaml_str(title)}",
        f"description: {yaml_str(f'Every {engine.label} check in {engine.repo_name}: what it shows, the SQL it runs and whether {engine.tool} check alerts on it.')}",
        "---",
        "",
        "<!-- Generated by scripts/gen_pages.py. Do not edit by hand. -->",
        "",
        f"# {title}",
        "",
        f"Each page shows the exact SQL that `{engine.tool} run` executes, how to read the "
        f"result and what to do about it. The **Alerts** column marks the checks that "
        f"`{engine.tool} check` evaluates against thresholds.",
        "",
        "| Check | What it shows | Alerts |",
        "|---|---|---|",
    ]
    for name, nav, desc, has_rule in entries:
        lines.append(f"| [`{name}`]({name}.md) | {desc} | {'yes' if has_rule else '-'} |")
    lines.append("")
    return "\n".join(lines)


def generate(engine: Engine, repo: Path) -> list[tuple[str, str]]:
    checks_dir = repo / "src" / engine.package / "checks"
    if not checks_dir.is_dir():
        sys.exit(f"not found: {checks_dir}")
    rules = load_rules(repo, engine.package)
    repo_url = f"https://github.com/workadrianoba/{engine.repo_name}"
    out_dir = DOCS / engine.key / "checks"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.md"):
        old.unlink()

    nav, entries = [], []
    for sql_file in sorted(checks_dir.glob("*.sql")):
        name = sql_file.stem
        text = sql_file.read_text(encoding="utf-8")
        page, nav_label = build_page(engine, name, text, rules, repo_url)
        (out_dir / f"{name}.md").write_text(page, encoding="utf-8", newline="\n")
        meta, _ = parse_sql(text)
        nav.append((nav_label, f"{engine.key}/checks/{name}.md"))
        entries.append((name, nav_label, meta.get("description", ""), name in rules))

    orphans = {p.stem for p in (NOTES / engine.key).glob("*.md")} - {e[0] for e in entries}
    if orphans:
        sys.exit(f"notes without a .sql file in {engine.repo_name}: {', '.join(sorted(orphans))}")
    (out_dir / "index.md").write_text(build_index(engine, entries), encoding="utf-8",
                                      newline="\n")
    print(f"{engine.label}: {len(entries)} check pages from {checks_dir}")
    return sorted(nav, key=lambda item: item[0].lower())


def write_nav(pg_nav, ora_nav, my_nav) -> None:
    def block(label, key, items):
        out = [f"  - {label}:",
               f"      - Getting started: {key}/getting-started.md",
               f"      - All checks: {key}/checks/index.md"]
        out += [f"      - {yaml_str(t)}: {p}" for t, p in items]
        return out

    lines = ["nav:", "  - Home: index.md"]
    lines += block("PostgreSQL", "postgresql", pg_nav)
    lines += block("Oracle", "oracle", ora_nav)
    lines += block("MySQL", "mysql", my_nav)
    lines += ["  - Monitoring: monitoring.md",
              "  - Privileges: privileges.md",
              "  - About: about.md"]
    text = MKDOCS.read_text(encoding="utf-8")
    new, n = re.subn(r"(# BEGIN generated nav\n).*?(# END generated nav)",
                     lambda m: m.group(1) + "\n".join(lines) + "\n" + m.group(2), text, flags=re.S)
    if n != 1:
        sys.exit("mkdocs.yml: nav markers not found")
    MKDOCS.write_text(new, encoding="utf-8", newline="\n")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--pg-repo", type=Path, default=ROOT.parent / "pg-health-check")
    p.add_argument("--oracle-repo", type=Path, default=ROOT.parent / "oracle-dba-toolkit")
    p.add_argument("--mysql-repo", type=Path, default=ROOT.parent / "mysql-health-check")
    args = p.parse_args()
    pg_nav = generate(PG, args.pg_repo)
    ora_nav = generate(ORA, args.oracle_repo)
    my_nav = generate(MY, args.mysql_repo)
    write_nav(pg_nav, ora_nav, my_nav)


if __name__ == "__main__":
    main()
