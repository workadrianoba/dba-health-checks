# dba-health-checks

Source of https://workadrianoba.github.io/dba-health-checks/, the reference site for
[pg-health-check](https://github.com/workadrianoba/pg-health-check),
[oracle-dba-toolkit](https://github.com/workadrianoba/oracle-dba-toolkit) and
[mysql-health-check](https://github.com/workadrianoba/mysql-health-check).

Check pages under `docs/<database>/checks/` are generated: edit the
notes in `scripts/notes/` and rerun the generator with the three tool repositories cloned next to this one.

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
python scripts/gen_pages.py          # --pg-repo PATH --oracle-repo PATH --mysql-repo PATH to override
mkdocs build --strict
mkdocs serve
```

Pushing to `main` builds the site with `mkdocs build --strict` and deploys it to GitHub Pages
(`.github/workflows/pages.yml`).
