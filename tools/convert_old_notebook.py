"""Convert a Blue-Cloud harmonization notebook (JSON query builder) to a SQL notebook.

The script runs the builder cells of the old notebook with no Beacon instance.
It then writes the recorded selects and filters as one SQL string.

Usage: python tools/convert_old_notebook.py <old.ipynb> <group> <name>
"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
from pathlib import Path

import nbformat
from beacon_api.query import JSONQuery
from beacon_api.query._from import FromTable
from beacon_api.query.filter import IsNotNullFilter, OrFilter, RangeFilter
from beacon_api.query.select import SelectColumn, SelectFunction, SelectLiteral

ROOT = Path(__file__).resolve().parents[1]
HARMONIZATION_DATE = "__HARMONIZATION_DATE__"
# The date of the last check of the queries on the EOSC-Marine instance.
CHECK_DATE = "2026-12-23"
NOW_CALL = re.compile(r"datetime\.now\(timezone\.utc\)\.strftime\([^)]*\)")
SKIP_CELL = re.compile(r"^%pip|Client\(|get_table_schema|^tables\s*$", re.M)
ATTRIBUTE_LITERAL = re.compile(r"^\w+\.(units|standard_name|long_name)$")

# One Beacon instance holds one table for each source. These are the default table names.
TABLES = {
    ("physics", "argo"): "argo",
    ("physics", "cora-pr"): "cora_pr",
    ("physics", "cora-ts"): "cora_ts",
    ("physics", "seadatanet"): "seadatanet",
    ("physics", "wod"): "wod",
    ("eutrophication", "bgc"): "cmems_bgc",
    ("eutrophication", "emodnet-chemistry"): "emodnet_chemistry",
    ("eutrophication", "wod"): "wod",
}

TITLES = {
    ("physics", "argo"): ("Argo", "Euro-Argo float profiles", "temperature and salinity"),
    ("physics", "cora-pr"): ("CORA profiles", "CMEMS CORA in-situ profiles", "temperature and salinity"),
    ("physics", "cora-ts"): ("CORA time series", "CMEMS CORA in-situ time series", "temperature and salinity"),
    ("physics", "seadatanet"): ("SeaDataNet", "SeaDataNet CDI temperature and salinity collection", "temperature and salinity"),
    ("physics", "wod"): ("World Ocean Database", "World Ocean Database (NOAA)", "temperature and salinity"),
    ("eutrophication", "bgc"): ("CMEMS BGC", "CMEMS in-situ biogeochemistry collection", "chlorophyll, oxygen and nutrients"),
    ("eutrophication", "emodnet-chemistry"): ("EMODnet Chemistry", "EMODnet Chemistry eutrophication collection", "chlorophyll, oxygen and nutrients"),
    ("eutrophication", "wod"): ("World Ocean Database", "World Ocean Database (NOAA)", "chlorophyll, oxygen and nutrients"),
}


def adapt(select, changes):
    """Apply the table differences to a select. Return None for an absent column."""
    if isinstance(select, SelectColumn):
        if select.column in changes["absent"]:
            return None
        new_name = changes["rename"].get(select.column)
        if new_name is None:
            return select
        return SelectColumn(new_name, select.alias or select.column)
    if isinstance(select, SelectFunction):
        args = [adapt(a, changes) for a in select.args or []]
        kept = [a for a in args if a is not None]
        if len(kept) < len(args):
            assert select.function == "coalesce" and kept, f"cannot remove an argument of {select.function}"
            if len(kept) == 1:
                only = kept[0]
                only.alias = select.alias
                return only
        if select.function in changes["cast"]:
            kept = [SelectFunction("try_arrow_cast", [kept[0], SelectLiteral(changes["cast"][select.function])])]
        return SelectFunction(select.function, kept, select.alias)
    return select


class Recorder(JSONQuery):
    """A JSON query that records the output path and sends nothing."""

    outputs: list = []

    def to_parquet(self, file_path, *args, **kwargs):
        Recorder.outputs.append(file_path)


class FakeTable:
    def query(self):
        return Recorder(None, FromTable("default"))


def ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def literal(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return repr(value)
    text = str(value).replace("'", "''").replace("{", "{{").replace("}", "}}")
    return "'" + text.replace(HARMONIZATION_DATE, "{harmonization_date}") + "'"


def expression(select) -> str:
    """Return the SQL of a select with no alias."""
    if isinstance(select, SelectColumn):
        return ident(select.column)
    if isinstance(select, SelectLiteral):
        return literal(select.value)
    if isinstance(select, SelectFunction):
        return f"{select.function}({', '.join(expression(a) for a in select.args or [])})"
    raise TypeError(f"Unsupported select: {select!r}")


def select_sql(select) -> str:
    alias = select.alias
    if alias == "COMMON_BDI_SNAPSHOT_DATE" and isinstance(select, SelectLiteral):
        return f"'{{snapshot_date}}' AS {ident(alias)}"
    if alias == "COMMON_BDI_MONOLITH_VERSION" and isinstance(select, SelectLiteral):
        return f"beacon_version() AS {ident(alias)}"
    sql = expression(select)
    if alias is None and not isinstance(select, SelectColumn):
        raise ValueError(f"Select has no output name: {select!r}")
    if alias is None or (isinstance(select, SelectColumn) and alias == select.column):
        return sql
    return f"{sql} AS {ident(alias)}"


def filter_sql(node, aliases: dict) -> str:
    def column(name):
        # SQL does not see a select alias in WHERE, so use the expression of the alias.
        return aliases.get(name, ident(name))

    if isinstance(node, RangeFilter):
        assert (node.gt_eq, node.lt_eq) == ("2000-01-01T00:00:00Z", "2000-12-31T23:59:59Z"), "only the year filter is supported"
        return f"{column(node.column)} >= '{{start}}'\n  AND {column(node.column)} <= '{{end}}'"
    if isinstance(node, IsNotNullFilter):
        return f"{column(node.column)} IS NOT NULL"
    if isinstance(node, OrFilter):
        parts = [filter_sql(f, aliases) for f in node.filters]
        return "(\n       " + "\n    OR ".join(parts) + "\n  )"
    raise TypeError(f"Unsupported filter: {node!r}")


def record(old_path: str):
    """Run the builder cells. Return (blocks, filters, output name, last year, known points)."""
    cells = ["".join(c["source"]) for c in json.load(open(old_path, encoding="utf-8"))["cells"] if c["cell_type"] == "code"]
    scope = {"tables": {"default": FakeTable()}}
    exec("from beacon_api import *\nimport numpy as np", scope)
    blocks, done, last_year = [], 0, None
    Recorder.outputs = []
    start_dir = os.getcwd()
    with tempfile.TemporaryDirectory() as work, contextlib.redirect_stdout(io.StringIO()):
        os.chdir(work)
        try:
            for source in cells:
                if SKIP_CELL.search(source):
                    continue
                loop = re.search(r"for year in range\(\s*1950\s*,\s*(\d+)\s*\)", source)
                if loop:
                    last_year = int(loop.group(1)) - 1
                    source = source.replace(loop.group(0), "for year in [2000]")
                exec(NOW_CALL.sub(repr(HARMONIZATION_DATE), source), scope)
                query = next((v for v in scope.values() if isinstance(v, Recorder)), None)
                if query is not None and len(query.selects) > done and not loop:
                    comment = re.search(r"^\s*#\s*(.+)$", source, re.M)
                    blocks.append((comment.group(1).strip() if comment else None, query.selects[done:]))
                    done = len(query.selects)
        finally:
            os.chdir(start_dir)
    assert last_year is not None and len(Recorder.outputs) == 1, "the year loop did not run"
    output_name = re.fullmatch(r"(.+)_2000\.parquet", os.path.basename(Recorder.outputs[0])).group(1)
    points = []
    for select in query.selects:
        if isinstance(select, SelectLiteral) and isinstance(select.value, str) and ATTRIBUTE_LITERAL.match(select.value):
            points.append(f"`{select.alias}` is the fixed text `'{select.value}'`, as in the Blue-Cloud notebook. It looks like a column name.")
    compiled = {"select": [s.to_dict() for s in query.selects], "filters": [f.to_dict() for f in query.filters]}
    return blocks, list(query.filters), output_name, last_year, points, compiled


def build_sql(blocks, filters, changes) -> str:
    blocks = [(comment, [a for a in (adapt(s, changes) for s in part) if a is not None]) for comment, part in blocks]
    selects = [s for _, part in blocks for s in part]
    aliases = {s.alias: expression(s) for s in selects if s.alias}
    lines, count = [], 0
    for comment, part in blocks:
        if lines:
            lines.append("")
        if comment:
            lines.append(f"    -- {comment.upper()}")
        for select in part:
            count += 1
            lines.append("    " + select_sql(select) + ("," if count < len(selects) else ""))
    where = "\n  AND ".join(filter_sql(f, aliases) for f in filters)
    note = ""
    if any(a for a in aliases if ident(a) not in where and aliases[a] in where and aliases[a] != ident(a) and "(" in aliases[a]):
        note = "-- WHERE cannot use an output name. It repeats the expression of the output column.\n"
    return "SELECT\n" + "\n".join(lines) + '\nFROM "{table}"\n' + note + "WHERE " + where + "\n", len(selects)


def build_notebook(group, name, sql, columns, output_name, last_year, points, changes):
    title, source, parameters = TITLES[(group, name)]
    snapshot = "{snapshot_date}" in sql
    table = TABLES[(group, name)]
    table_variable = f"BEACON_TABLE_{table.upper()}"
    known = [
        "The time filter uses text values, for example `'2000-01-01T00:00:00Z'`. The Blue-Cloud notebook sent the same values.",
        f"The Blue-Cloud notebook stopped at the year {last_year}. This notebook stops at the current year.",
    ] + points
    for old_name, new_name in changes["rename"].items():
        known.append(f"The table has no column `{old_name}`. The output column `{old_name}` holds the value of `{new_name}`.")
    if changes["absent"]:
        names = ", ".join(f"`{c}`" for c in changes["absent"])
        known.append(f"The table does not have these columns of the Blue-Cloud source: {names}. The query does not use them.")
    for function_name, type_name in changes["cast"].items():
        known.append(f"The flag columns of the table are not of the type `{type_name}`. The query casts each input of `{function_name}` to `{type_name}`.")
    intro = f"""# {title}: {parameters}

This notebook maps the {source} to the common columns of the merged {group} product.

| | |
|---|---|
| Source | {source} |
| Source table | `{table}` |
| Parameters | {parameters.capitalize()} |
| Output columns | {columns} |
| Output files | `output/{output_name}_<year>.parquet`, one file for each year from 1950 |

```{{note}}
The query ran on the EOSC-Marine instance on {CHECK_DATE}, for one year and with a row limit.
A full run for all years is not done yet.
```

## Known points

""" + "\n".join(f"- {p}" for p in known)

    required = '("BEACON_URL", BEACON_URL), ("SNAPSHOT_DATE", SNAPSHOT_DATE)' if snapshot else '("BEACON_URL", BEACON_URL),'
    config = (
        "import os\n\n"
        'BEACON_URL = os.environ.get("BEACON_URL", "")\n'
        'BEACON_TOKEN = os.environ.get("BEACON_TOKEN") or None\n'
        f'BEACON_TABLE = os.environ.get("{table_variable}", "{table}")\n'
        + ('SNAPSHOT_DATE = os.environ.get("SNAPSHOT_DATE", "")\n' if snapshot else "")
        + f"\nfor variable, value in ({required}):\n"
        "    if not value:\n"
        '        raise RuntimeError(f"Set the environment variable {variable} before you run this notebook.")'
    )
    config_text = "## Configuration\n\nThe notebook reads its settings from environment variables.\n\n| Variable | Necessary | Content |\n|---|---|---|\n| `BEACON_URL` | Yes | The address of the EOSC-Marine Beacon instance. |\n| `BEACON_TOKEN` | No | The access token, if the instance needs one. |\n| `" + table_variable + "` | No | The table of this source. The default is `" + table + "`. |"
    if snapshot:
        config_text += "\n| `SNAPSHOT_DATE` | Yes | The date of the source snapshot, for example `2026-01-14T00:00:00Z`. |"
    connect = (
        "from beacon_api import Client\n\n"
        "client = Client(BEACON_URL, jwt_token=BEACON_TOKEN)\n"
        "client.check_status()\n"
        "client.list_tables()[BEACON_TABLE].get_table_schema_arrow()"
    )
    assert '"""' not in sql and "\\" not in sql
    sql_cell = 'SQL = """\n' + sql + '"""'
    run = (
        "import os\n"
        "from datetime import datetime, timezone\n\n"
        'OUTPUT_DIR = "output"\n'
        "os.makedirs(OUTPUT_DIR, exist_ok=True)\n"
        'harmonization_date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")\n'
        "failed_years = []\n\n"
        "for year in range(1950, datetime.now(timezone.utc).year + 1):\n"
        "    query = SQL.format(\n"
        "        table=BEACON_TABLE,\n"
        '        start=f"{year}-01-01T00:00:00Z",\n'
        '        end=f"{year}-12-31T23:59:59Z",\n'
        + ("        snapshot_date=SNAPSHOT_DATE,\n" if snapshot else "")
        + "        harmonization_date=harmonization_date,\n"
        "    )\n"
        f'    output_file = os.path.join(OUTPUT_DIR, f"{output_name}_{{year}}.parquet")\n'
        "    try:\n"
        "        client.sql_query(query).to_parquet(output_file)\n"
        '        print(f"{year}: saved {output_file}")\n'
        "    except Exception as error:\n"
        "        failed_years.append(year)\n"
        '        print(f"{year}: failed: {error}")\n\n'
        'print(f"Failed years: {failed_years}")'
    )
    query_text = "## Query\n\nOne SQL query makes all output columns.\nA comment starts each block of columns.\nThe run cell fills in the values in braces."
    run_text = "## Run\n\nThe loop runs the query for each year and writes one Parquet file for each year.\nA year that fails does not stop the loop. The last line shows the years that failed."
    cells = [
        ("markdown", intro, None),
        ("markdown", config_text, None),
        ("code", config, "config"),
        ("markdown", "## Connect\n\nThe last line shows the schema of the table.", None),
        ("code", connect, None),
        ("markdown", query_text, None),
        ("code", sql_cell, "sql"),
        ("markdown", run_text, None),
        ("code", run, "run"),
    ]
    nb = nbformat.v4.new_notebook()
    nb.metadata = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
    }
    for index, (kind, text, tag) in enumerate(cells):
        cell = nbformat.v4.new_markdown_cell(text) if kind == "markdown" else nbformat.v4.new_code_cell(text)
        cell["id"] = f"{group}-{name}-{index + 1}"
        if tag:
            cell.metadata["tags"] = [tag]
        nb.cells.append(cell)
    return nb


def main(old_path, group, name):
    blocks, filters, output_name, last_year, points, compiled = record(old_path)
    # The tests compare the SQL of the notebook with this record of the old query.
    fixture = ROOT / "tests" / "expected_queries" / group / f"{name}.json"
    fixture.parent.mkdir(parents=True, exist_ok=True)
    with open(fixture, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(compiled, handle, indent=1)
        handle.write("\n")
    changes = json.loads((ROOT / "tools" / "source_changes.json").read_text(encoding="utf-8"))[f"{group}/{name}"]
    sql, columns = build_sql(blocks, filters, changes)
    nb = build_notebook(group, name, sql, columns, output_name, last_year, points, changes)
    target = ROOT / "book" / "harmonization" / group / f"{name}.ipynb"
    target.parent.mkdir(parents=True, exist_ok=True)
    nbformat.validate(nb)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        nbformat.write(nb, handle)
    print(f"Wrote {target}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("Usage: python tools/convert_old_notebook.py <old.ipynb> <group> <name>")
    main(*sys.argv[1:])
