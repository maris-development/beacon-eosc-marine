# Beacon for EOSC-Marine Book Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Jupyter Book skeleton and convert the 8 Blue-Cloud harmonization notebooks to SQL on Beacon 2.1.0.

**Architecture:** A Jupyter Book 2 project in `book/`. Each harmonization notebook holds one visible SQL string and a year loop that calls `client.sql_query(...).to_parquet(...)`. A pytest suite checks each notebook offline: structure, SQL parse, and output columns against the old notebook.

**Tech Stack:** Python 3.10+, `beacon-api>=1.3.4`, Jupyter Book 2 (`jupyter-book>=2`), `nbformat`, `sqlglot`, `pytest`, GitHub Actions, GitHub Pages.

**Spec:** `docs/superpowers/specs/2026-12-21-eosc-marine-book-design.md`

## Global Constraints

- Target Beacon version: 2.1.0. Docs: `https://docs.beacon-datalake.org/`. Python SDK docs: `https://maris-development.github.io/beacon-py/`.
- Old notebooks: `maris-development/beacon-blue-cloud`, folder `notebook-examples/1.5.0 (latest)/harmonization`. Get each one with `gh api "repos/maris-development/beacon-blue-cloud/contents/<url-encoded path>" -H "Accept: application/vnd.github.raw"`.
- No notebook executes. The instances are down. Commit notebooks with no outputs and `execution_count: null`.
- No token, password or real-looking instance URL in a file. Use `https://beacon.example.org` in prose only.
- The SQL is visible in the notebook. Do not move it to a module or a `.sql` file.
- Keep each output column name and the column order of the old notebook.
- Quote each column and alias with double quotes in SQL. Escape a single quote in a literal as `''`.
- All prose in the book follows ASD-STE100: active voice, simple present, max 20 words per instruction, no em-dashes.
- Commit messages: imperative summary, about 50 characters, no trailers.
- Do not run `git push`. Do not create a tag.

## Review Focus

1. `BEACON_URL` is not set: the notebook stops in the configuration cell with a message that names the variable. (Task 2 test `test_config_cell`.)
2. A column name has a space, slash or colon, for example `"Instrument / gear type"` or `"yyyy-mm-ddThh:mm:ss.sss"`: the SQL quotes it and parses. (Task 2 test `test_sql_parses`.)
3. The SQL has a `{` or `}` that is not a placeholder: `str.format` fails. (Task 2 test `test_sql_formats`.)
4. The `WHERE` clause uses a select alias such as `COMMON_TIME`: DataFusion rejects it. (Task 2 test `test_where_uses_source_columns`.)
5. One year fails or has no rows: the loop continues, and the last cell prints the failed years. (Task 2 test `test_loop_reports_failures`.)

---

## File Structure

```
myst.yml                               book config and table of contents
requirements.txt                       runtime and build packages
requirements-dev.txt                   pytest, sqlglot, nbformat
.gitignore                             _build/, output/, __pycache__/, .ipynb_checkpoints/
README.md                              purpose, build, test, release
book/intro.md
book/get-started/index.md              stub
book/sources/index.md                  stub
book/merged/index.md                   stub
book/harmonization/index.md
book/harmonization/physics/{argo,cora-pr,cora-ts,seadatanet,wod}.ipynb
book/harmonization/eutrophication/{bgc,emodnet-chemistry,wod}.ipynb
book/reference/sql-examples.md
book/reference/links.md
tools/extract_old_columns.py           old notebook -> list of output column names
tests/expected_columns/<group>/<name>.json
tests/test_harmonization.py
tests/test_extract_old_columns.py
.github/workflows/book.yml
```

---

### Task 1: Book skeleton and publication workflow

**Files:**
- Create: `myst.yml`, `requirements.txt`, `requirements-dev.txt`, `.gitignore`, `book/intro.md`, `book/get-started/index.md`, `book/sources/index.md`, `book/merged/index.md`, `book/harmonization/index.md`, `book/reference/links.md`, `book/reference/sql-examples.md`, `.github/workflows/book.yml`
- Modify: `README.md`

**Interfaces:**
- Produces: the `toc` in `myst.yml`. Tasks 3 and 4 add their notebooks under the `harmonization` entry.

- [ ] **Step 1: Write `myst.yml`**

Project title: `Beacon for EOSC-Marine`. GitHub: `maris-development/beacon-eosc-marine`. Site template: `book-theme`.
`toc` order: `book/intro.md`, then parts `Get started`, `Query a source`, `Use merged data`, `How we merge`, `Reference`. `How we merge` has two children groups, `Physics` and `Eutrophication`, empty for now.
Do not pass `--execute` to the build, so the build runs no notebook.

- [ ] **Step 2: Write the pages**

- `intro.md`: what Beacon is (2 sentences), what the book has, the line "This book targets Beacon 2.1.0.", the line "The EOSC-Marine instances are not available yet.".
- Three stub pages: a title and the sentence "This part comes in a later release.".
- `harmonization/index.md`: what harmonization is; the `COMMON_*` column idea; how to run a notebook (set `BEACON_URL`, `BEACON_TABLE`, `BEACON_TOKEN`); the output (`output/<source>_<year>.parquet`); one paragraph: MARIS loads the Parquet files into the merged Beacon instance. This step is not in this repository.
- `reference/links.md`: links to `https://docs.beacon-datalake.org/` (home, SQL guide, function reference, Python SDK page), `https://maris-development.github.io/beacon-py/`, `https://github.com/maris-development/beacon`, `https://github.com/maris-development/beacon-py`. Find the exact page paths on the docs site. Do not guess a path.
- `reference/sql-examples.md`: one `client.sql_query(...)` example for each of: select and limit, time range, bounding box, attribute column (`"TEMP.units"`), `coalesce`, a mapping function (`map_wod_quality_flag`), `to_parquet`, `to_netcdf`. Table name `default`. Take the function signatures from `docs/docs/2.1.0/sql/function-reference.md` in `maris-development/beacon` at tag `v2.1.0`.

- [ ] **Step 3: Write `requirements.txt`, `requirements-dev.txt`, `.gitignore`**

`requirements.txt`: `beacon-api>=1.3.4`, `jupyter-book>=2`, `pandas`, `pyarrow`.
`requirements-dev.txt`: `-r requirements.txt`, `pytest`, `sqlglot`, `nbformat`.

- [ ] **Step 4: Write `.github/workflows/book.yml`**

Trigger: push to `main`, and `workflow_dispatch`. Jobs: install `requirements-dev.txt`, run `pytest`, run `jupyter book build --html`, upload `_build/html` with `actions/upload-pages-artifact`, deploy with `actions/deploy-pages`. Permissions: `pages: write`, `id-token: write`. Set `BASE_URL: /beacon-eosc-marine` for the build.

- [ ] **Step 5: Write `README.md`**

Sections: purpose, link to the old repository, build (`pip install -r requirements-dev.txt`, `jupyter book build --html`), test (`pytest`), release (a tag `v<beacon version>-<n>`, for example `v2.1.0-1`, plus a GitHub release).

- [ ] **Step 6: Verify the build**

Run: `pip install -r requirements-dev.txt` then `jupyter book build --html`
Expected: exit code 0, and `_build/html/index.html` exists. The log has no "not found" warning for a `toc` entry.

- [ ] **Step 7: Commit**

`git commit -m "Add Jupyter Book skeleton and Pages workflow"`

---

### Task 2: Offline checks for harmonization notebooks

**Files:**
- Create: `tools/extract_old_columns.py`, `tests/test_extract_old_columns.py`, `tests/test_harmonization.py`, `tests/expected_columns/physics/{argo,cora-pr,cora-ts,seadatanet,wod}.json`, `tests/expected_columns/eutrophication/{bgc,emodnet-chemistry,wod}.json`

**Interfaces:**
- Produces: the notebook contract below. Tasks 3 and 4 must satisfy it.

**Notebook contract** (the tests enforce this):

| Cell | Content |
|---|---|
| 1, markdown | Title, source, parameters, output files, and the exact sentence `Not run against a live instance yet.` |
| 2, code, tag `config` | Reads `BEACON_URL`, `BEACON_TOKEN` (optional), `BEACON_TABLE` (default `"default"`) and `SNAPSHOT_DATE` with `os.environ`. Raises `RuntimeError` that names the variable if `BEACON_URL` or `SNAPSHOT_DATE` is empty. Has no `http` string. |
| 3, code | `client = Client(BEACON_URL, jwt_token=BEACON_TOKEN)`, `client.check_status()`, prints the schema of `BEACON_TABLE`. |
| 4, code, tag `sql` | Exactly one statement: `SQL = """..."""`. Placeholders: `{table}`, `{start}`, `{end}`, `{snapshot_date}`, `{harmonization_date}`. No other brace. |
| 5, code, tag `run` | Loop `for year in range(1950, datetime.now(timezone.utc).year + 1)`. Writes `output/<source>_<year>.parquet`. Catches an exception per year, appends the year to `failed_years`, continues. Prints `failed_years` after the loop. |

`COMMON_BDI_MONOLITH_VERSION` is `beacon_version()` in SQL. `COMMON_HARMONIZATION_DATE` is `'{harmonization_date}'`. `COMMON_BDI_SNAPSHOT_DATE` is `'{snapshot_date}'`. A notebook has these three columns only if the old notebook has them.

- [ ] **Step 1: Write the failing test for the extractor**

`tests/test_extract_old_columns.py`:

```python
SRC = '''
qb = tables['default'].query()
qb = (qb
    .add_select_column("a")
    .add_select_column("b", "B")
    .add_select(SelectColumn("c"))
    .add_select(SelectColumn("c.units", alias="C_UNITS"))
    .add_select(SelectLiteral("x", "LIT"))
    .add_select(SelectFunction("f", [SelectColumn("a"), SelectFunction("g", [SelectColumn("b")], "INNER")], alias="FN"))
    .add_select(SelectFunction("h", [], "H"))
    .add_select_coalesced(["a", "b"], "CO")
)
'''
def test_columns_in_order():
    assert columns_from_source(SRC) == ["a", "B", "c", "C_UNITS", "LIT", "FN", "H", "CO"]
```

- [ ] **Step 2: Run it. Expected: FAIL, `columns_from_source` is not defined.**

Run: `pytest tests/test_extract_old_columns.py -v`

- [ ] **Step 3: Implement `tools/extract_old_columns.py`**

- `columns_from_source(source: str) -> list[str]`: parse with `ast`. Collect each call to `add_select`, `add_select_column`, `add_select_coalesced` in source order (sort by `lineno`, `col_offset` of the call's attribute end). The output name is the alias, or the column name if there is no alias. Alias position: `add_select_column(col, alias)`, `SelectColumn(col, alias)`, `SelectLiteral(value, alias)`, `SelectFunction(name, args, alias)`, `add_select_coalesced(cols, alias)`; also the keyword `alias=`. Ignore a `Select*` call that is an argument of another `Select*` call.
- `columns_from_notebook(path: str) -> list[str]`: join the code cells, drop lines that start with `%` or `!`, call `columns_from_source`.
- CLI: `python tools/extract_old_columns.py <old.ipynb> <out.json>` writes a JSON list.

- [ ] **Step 4: Run the test. Expected: PASS.**

- [ ] **Step 5: Generate the 8 expected-column files**

Download the 8 old notebooks to a temporary directory outside the repository. Run the CLI on each one. Write to `tests/expected_columns/<group>/<name>.json`.
Check: `argo.json` starts with `"__entry_key", "SOURCE_BDI", "COMMON_BDI_SNAPSHOT_DATE"` and has no duplicate that the old notebook does not have. If an old notebook has a duplicate output name, keep the first and write the case in the commit body.

- [ ] **Step 6: Write `tests/test_harmonization.py`**

Parametrize over the 8 `(group, name)` pairs. Helpers: `load(group, name)` with `nbformat.read`; `sql_of(nb)` gets the `sql`-tagged cell and reads the `SQL` value with `ast.literal_eval`; `PARAMS = dict(table="default", start="2000-01-01T00:00:00Z", end="2000-12-31T23:59:59Z", snapshot_date="2026-01-01T00:00:00Z", harmonization_date="2026-01-01T00:00:00Z")`.

Tests:

- `test_no_outputs`: each code cell has `outputs == []` and `execution_count is None`.
- `test_no_secret`: the raw file text has no `eyJ` and no `maris.nl`.
- `test_first_cell_note`: cell 1 is markdown and contains `Not run against a live instance yet.`.
- `test_config_cell`: the `config` cell contains `BEACON_URL`, `BEACON_TABLE`, `SNAPSHOT_DATE`, `RuntimeError`; it contains no `http`. Run the cell source with `exec` and an environment with no `BEACON_URL`: it raises `RuntimeError` and the message contains `BEACON_URL`.
- `test_sql_formats`: `string.Formatter().parse(sql)` yields only field names from `PARAMS`; `sql.format(**PARAMS)` raises nothing.
- `test_sql_parses`: `sqlglot.parse_one(sql.format(**PARAMS), read="postgres")` returns a `Select` with a `FROM` on table `default`.
- `test_columns_match_old`: `[e.alias_or_name for e in parsed.expressions]` equals the JSON list in `tests/expected_columns/<group>/<name>.json`.
- `test_where_uses_source_columns`: no column in the `WHERE` tree has a name that starts with `COMMON_` or `SOURCE_`.
- `test_loop_reports_failures`: the `run` cell contains `failed_years`, `to_parquet`, `sql_query` and `SQL.format(`. Run the cell with `exec` and a fake `client` whose `sql_query` raises for year 1950 and returns an object with a no-op `to_parquet` for other years; patch `os.makedirs`. After the run, `failed_years == [1950]`.

- [ ] **Step 7: Run the suite. Expected: `test_extract_old_columns` passes; all 8 parametrized notebook cases FAIL with file not found.**

Run: `pytest -v`

- [ ] **Step 8: Commit**

`git commit -m "Add offline checks for harmonization notebooks"`

---

### Task 3: Physics notebooks

**Files:**
- Create: `book/harmonization/physics/argo.ipynb`, `cora-pr.ipynb`, `cora-ts.ipynb`, `seadatanet.ipynb`, `wod.ipynb`
- Modify: `myst.yml` (add the 5 notebooks under `How we merge` > `Physics`)

**Interfaces:**
- Consumes: the notebook contract of Task 2; `tests/expected_columns/physics/*.json`.

Conversion rules (from the spec):

| JSON builder | SQL |
|---|---|
| `add_select_column("x", "Y")` | `"x" AS "Y"` |
| `SelectLiteral("v", "Y")` | `'v' AS "Y"` |
| `SelectFunction("f", [a, b], "Y")` | `f(a, b) AS "Y"` |
| `add_select_coalesced([a, b], "Y")` | `coalesce("a", "b") AS "Y"` |
| `Functions.try_cast_to_type(x, np.int64)` | `try_cast(x AS BIGINT)` |
| `add_range_filter("COMMON_TIME", s, e)` | `"<source time column>" >= TIMESTAMP '{start}' AND "<source time column>" <= TIMESTAMP '{end}'` |
| `OrFilter([IsNotNullFilter(a), IsNotNullFilter(b)])` | `("a" IS NOT NULL OR "b" IS NOT NULL)` |

More rules:
- `FROM "{table}"`.
- A SQL comment line (`-- METADATA`, `-- TIME, POSITION, DEPTH`, `-- TEMPERATURE`, ...) starts each block. Use the block names of the old notebook cells.
- `{start}` and `{end}` use the form `YYYY-MM-DD HH:MM:SS`. The run cell passes `f"{year}-01-01 00:00:00"` and `f"{year}-12-31 23:59:59"`.
- If the old time filter is on an alias of a `coalesce`, repeat the `coalesce(...)` expression in `WHERE`.
- Keep `"__entry_key"` where the old notebook has it. Add the SQL comment `-- Replace this column if the table does not have it.` on the line above.
- A numeric literal stays numeric (`-10000000000.0`). A string literal uses single quotes.
- Replace a hard-coded version or date literal per the notebook contract. Keep each other literal unchanged, also one that looks wrong (for example the literal `'PRES.standard_name'` in Argo). List each such case in the notebook's first cell under "Known points".
- Output file name: `output/<name>_<year>.parquet`, with `<name>` from the old notebook (`argo`, `wod`, ...).

- [ ] **Step 1: Convert `argo.ipynb`**

Build the notebook per the contract. Write it with `nbformat` (`nbformat.v4`), kernel `python3`.

- [ ] **Step 2: Run the Argo case. Expected: PASS for all tests of `physics/argo`.**

Run: `pytest tests/test_harmonization.py -k "physics and argo" -v`

- [ ] **Step 3: Convert `cora-pr`, `cora-ts`, `seadatanet`, `wod` the same way. Run the tests after each one.**

Run: `pytest tests/test_harmonization.py -k physics -v`
Expected: 5 notebooks pass all tests.

- [ ] **Step 4: Check each function name against the 2.1.0 function reference**

For each function in the 5 SQL strings, find it in `docs/docs/2.1.0/sql/function-reference.md` (tag `v2.1.0`) or in the DataFusion built-ins. Check the argument count. If a function is absent, stop and report it. Do not replace it.

- [ ] **Step 5: Add the notebooks to `myst.yml`. Build.**

Run: `jupyter book build --html`
Expected: exit code 0; 5 pages under `How we merge` > `Physics`.

- [ ] **Step 6: Commit**

`git commit -m "Convert physics harmonization notebooks to SQL"`

---

### Task 4: Eutrophication notebooks

**Files:**
- Create: `book/harmonization/eutrophication/bgc.ipynb`, `emodnet-chemistry.ipynb`, `wod.ipynb`
- Modify: `myst.yml` (add the 3 notebooks under `How we merge` > `Eutrophication`)

**Interfaces:**
- Consumes: the notebook contract of Task 2; the conversion rules of Task 3; `tests/expected_columns/eutrophication/*.json`.

- [ ] **Step 1: Convert `emodnet-chemistry.ipynb`**

This notebook has column names with spaces, slashes and colons (`"Water body chlorophyll-a"`, `"Instrument / gear type"`, `"yyyy-mm-ddThh:mm:ss.sss"`). Quote each one.
The old notebook gives an alias to an inner function call (`SelectFunction(..., "COMMON_CHLOROPHYLL_L05")` inside `nvl2`). Drop the inner alias. Keep the outer alias.

- [ ] **Step 2: Run its tests. Expected: PASS.**

Run: `pytest tests/test_harmonization.py -k "eutrophication and emodnet" -v`

- [ ] **Step 3: Convert `bgc` and `wod`. Run the tests after each one.**

Run: `pytest tests/test_harmonization.py -k eutrophication -v`
Expected: 3 notebooks pass all tests.

- [ ] **Step 4: Check each function name against the 2.1.0 function reference, as in Task 3 Step 4.**

- [ ] **Step 5: Add the notebooks to `myst.yml`. Run the full suite and the build.**

Run: `pytest -v` then `jupyter book build --html`
Expected: all tests pass; exit code 0; 3 pages under `How we merge` > `Eutrophication`.

- [ ] **Step 6: Commit**

`git commit -m "Convert eutrophication harmonization notebooks to SQL"`

---

## Not in this plan

- Content for parts 1 to 3 of the book. This needs a second plan when the instances are up.
- A run against a live instance.
- A push, a tag or a release.
