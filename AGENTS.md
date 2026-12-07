# Backend regression contract

These requirements apply only to AI agents changing the Planning Automation
backend repository. They do not apply to sibling projects or global agent
behavior. The shipped application code and reviewed business rules are
authoritative; never loosen a test merely to make changed behavior pass.

## Definition of done

1. Add or update a meaningful regression example for every behavior, calculation,
   permission, persistence, import, planning, report or delivery change. A defect
   fix must retain a test that fails without the fix.
2. Run the relevant focused tests while developing and `python -m pytest -q`
   before completion, using the repository virtual environment when available.
   Code hygiene guards (`tests/test_codebase_hygiene.py` and `ruff check app` in
   CI) must stay green: no unused imports, duplicate definitions, bare excepts,
   or direct `subprocess.run` calls to `runtime/*.cjs` outside `app/node_runtime.py`.
3. Refresh Ravi's packaged source map with `python scripts/refresh_ravi_source_map.py`
   whenever `app/**/*.py`, `app/ravi/knowledge/topics.json`, or sibling frontend
   source files change. Ravi behavior changes must keep `app/ravi/knowledge/topics.json`
   and its regression coverage synchronized with the shipped implementation.
4. Report the checks run and their outcomes, failures believed to be unrelated,
   and any staging or live-model acceptance that remains unverified. Do not claim
   completion while a required check is omitted without clearly stating why.
6. For any run that adds a feature, changes user-visible behavior, or fixes a
   user-facing bug, record plain non-technical Turkish release note(s) in
   `data/app-updates.json` following the standalone-vs-bundled rules in
   [`../AGENTS.md`](../AGENTS.md) so the change appears in **Uygulama
   güncellemeleri → Neler değişti?**, and verify `tests/test_app_updates_seed.py`.
