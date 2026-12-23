# Beacon for EOSC-Marine: book and harmonization notebooks

Date: 2026-12-21. Status: draft, not approved.

## Intent

The Blue-Cloud examples move to EOSC-Marine. This repository replaces
`maris-development/beacon-blue-cloud` as the place for Beacon examples.
The examples become a Jupyter Book for researchers.
The harmonization notebooks move from the JSON query builder to SQL on Beacon 2.1.0.

## Readers

Researchers, mostly. They want to find data and get a subset fast.
The harmonization part is background for them. It shows how MARIS makes the merged products.

## Goals

1. A Jupyter Book with a researcher-first chapter order.
2. The 8 harmonization notebooks of `1.5.0 (latest)`, converted to SQL.
3. The notebooks use the `beacon-api` package (1.3.4 or later) and `client.sql_query()`.
4. Versions through git tags and GitHub releases. No version folders.
5. Links to the Beacon documentation and short SQL examples in the book.

## Non-goals

- A port of the old workshop, hackathon and `0.x`/`1.0.x` notebooks.
- A change to the columns of the merged product. The `COMMON_*` columns stay the same.
- Live execution of notebooks. The EOSC-Marine instances are not up.

## Anti-goals

- A notebook that hides the SQL in a helper module. The reader must see the full query.
- A token or password in a notebook or in a notebook output.
- An invented instance URL that looks real.

## Constraints

- The instances are down. No query can run against real data.
- Beacon 2.1.0 is the target version. Documentation: <https://docs.beacon-datalake.org/>.
- The mapping functions that the old notebooks call are all in the 2.1.0 function reference.
- In SQL, an attribute column needs double quotes: `"LATITUDE.units"`, `".featureType"`.
- One Beacon instance holds one table for each source.

## Approaches

| | Approach | Trade-off |
|---|---|---|
| A | Researcher-first book, all four parts written now | Correct structure. Parts 1 to 3 stay unverified until the instances are up. |
| B | Harmonization only, book as skeleton | Fast. Researchers get little from the book. |
| C | Port all old notebooks 1:1 | Many notebooks overlap. The book becomes an archive. |

Decision by Robin: approach A, built in the order of B. The harmonization part comes first.

## Design

### Repository layout

```
myst.yml                      book configuration and table of contents
requirements.txt              beacon-api>=1.3.4, jupyter-book, pandas, pyarrow
README.md
book/
  intro.md
  get-started/                part 1, stub pages in the first delivery
  sources/                    part 2, stub pages in the first delivery
  merged/                     part 3, stub pages in the first delivery
  harmonization/
    index.md                  what harmonization is, the COMMON_* columns, how to run
    physics/                  argo, cora-pr, cora-ts, seadatanet, wod
    eutrophication/           bgc, emodnet-chemistry, wod
  reference/
    sql-examples.md           short SQL patterns for Beacon
    links.md                  links to Beacon docs
.github/workflows/book.yml    build the book, publish to GitHub Pages
```

### Chapter order

1. Get started: install, connect, list tables, first SQL query.
2. Query a source: one notebook per source.
3. Use merged data: query the merged physics and eutrophication products.
4. How we merge: the harmonization notebooks.
5. Reference: SQL examples and links.

### Harmonization notebook pattern

Each notebook has the same cells, in this order:

1. A markdown cell: the source, the parameters, the output files.
2. A configuration cell: `BEACON_URL`, `BEACON_TOKEN` and the table of the source, read from environment variables.
   The URL has no default. The notebook stops with a clear message if the variable is not set.
3. A connect cell: `Client(...)`, `check_status()`, the table schema.
4. One SQL string. A SQL comment starts each block: metadata, time and position, depth, then one block per parameter.
   The string has two placeholders, `{start}` and `{end}`, for the year filter.
5. A loop from 1950 to the current year. Each turn calls
   `client.sql_query(sql.format(...)).to_parquet("output/<source>_<year>.parquet")`.

Conversion rules from the JSON builder to SQL:

| JSON builder | SQL |
|---|---|
| `add_select_column("x", "Y")` | `"x" AS "Y"` |
| `SelectLiteral("v", "Y")` | `'v' AS "Y"` |
| `SelectFunction("f", [a, b], "Y")` | `f(a, b) AS "Y"` |
| `add_select_coalesced([a, b], "Y")` | `coalesce("a", "b") AS "Y"` |
| `Functions.try_cast_to_type(x, np.int64)` | `try_cast(x AS BIGINT)` |
| `add_range_filter` | `WHERE ... >= TIMESTAMP '...' AND ... <= TIMESTAMP '...'` |
| `OrFilter([IsNotNullFilter(a), IsNotNullFilter(b)])` | `("a" IS NOT NULL OR "b" IS NOT NULL)` |

The conversion keeps each output column name and the column order of the old notebook.
The filter uses the source column, not the alias, because SQL does not see a select alias in `WHERE`.

### Reference pages

- `links.md`: Beacon docs home, SQL guide, function reference, Python SDK docs, Beacon and beacon-py on GitHub.
- `sql-examples.md`: select and filter, bounding box, time range, attribute columns, `coalesce`, a mapping function, output to Parquet and NetCDF.
  Each example is a `client.sql_query(...)` call.

### Versions

- One `main` branch.
- A tag per release: `v<beacon version>`, with a suffix for a book-only change, for example `v2.1.0-1`.
- The book intro names the Beacon version it targets.

### Publication

A GitHub Action builds the book on each push to `main` and publishes to GitHub Pages.
The build does not execute notebooks. The notebooks are committed without outputs.

### Verification while the instances are down

- Each notebook must be valid JSON and must pass `jupyter-book build`.
- Each SQL string must parse. The builder parses it with a SQL parser or with `beacondb`, if `beacondb` accepts the functions.
- A script compares the output column names of each SQL string with the alias list of the old notebook.
- Each notebook carries a note with the date of the last check on the EOSC-Marine instance.

## Calls by Claude (not decided by Robin)

- Jupyter Book 2 (`myst.yml`), not Jupyter Book 1.
- Tag scheme `v<beacon version>-<n>`.
- Environment variables for URL and token, with no default URL.
- SQL inline in the notebook, one string per notebook.
- GitHub Pages for publication.
- Parts 1 to 3 are stub pages in the first delivery. Their content is a second delivery.
  Second delivery (2026-12-23): parts 1 and 2 are markdown pages with examples that ran on the instance.
  Part 3 describes the common columns. The instance has no merged table.

## Open points

1. **Merge step.** The old repository has no notebook that merges the yearly Parquet files.
   The `1.2.0` "merge" notebooks only query a merged Beacon instance.
   Assumption: MARIS loads the Parquet files into the merged instance outside this repository.
   The book explains this in one paragraph and adds no merge notebook.
   Robin must confirm this.
2. **Instance layout and column names.** Decision by Robin (2026-12-21): one Beacon instance holds one table for each source.
   Each notebook reads `BEACON_URL` and its own `BEACON_TABLE_<SOURCE>` variable.
   The default table names (`argo`, `cora_pr`, `cora_ts`, `seadatanet`, `wod`, `cmems_bgc`, `emodnet_chemistry`) are confirmed by Robin (2026-12-22).
   Check on the instance (2026-12-23): the tables keep the Blue-Cloud names, with the differences in `tools/source_changes.json`.
   `cora_pr` has no `DEPH_ADJUSTED` columns. `cora_ts` has no `PRES_ADJUSTED` columns. The SeaDataNet flag columns are of the type double.
3. **`__entry_key`.** Three old notebooks select this column. It comes from the Beacon Binary Format.
   Check on the instance (2026-12-23): no table has it. The output column `__entry_key`
   holds `.source_file`, or `.id` for `wod`. Both hold the path of the source file. Confirmed by Robin (2026-12-23).
4. **Snapshot literals.** Old notebooks hold fixed values, for example `COMMON_BDI_SNAPSHOT_DATE = 2026-01-14`.
   Call by Claude: these become variables in the configuration cell with no default.
   The notebook stops if one is not set. `COMMON_BDI_MONOLITH_VERSION` comes from `beacon_version()`.

## Left to the builder

- The exact text of the stub pages and the reference pages.
- The choice of SQL parser for the check.
- The format of the comparison script.
