# dba-health-checks

Source of https://workadrianoba.github.io/dba-health-checks/, the reference site for
[pg-health-check](https://github.com/workadrianoba/pg-health-check) and
[oracle-dba-toolkit](https://github.com/workadrianoba/oracle-dba-toolkit).

Check pages under `docs/postgresql/checks/` and `docs/oracle/checks/` are generated: edit the
notes in `scripts/notes/` and rerun the generator with both tool repositories cloned next to this one.

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
python scripts/gen_pages.py          # --pg-repo PATH --oracle-repo PATH to override
mkdocs build --strict
mkdocs serve
```

Pushing to `main` builds the site with `mkdocs build --strict` and deploys it to GitHub Pages
(`.github/workflows/pages.yml`).
