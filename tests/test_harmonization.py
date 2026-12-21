"""Offline checks for the harmonization notebooks. No Beacon instance is necessary."""
import ast
import json
import string
from pathlib import Path

import nbformat
import pytest
import sqlglot
from sqlglot import exp

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = [
    ("physics", "argo"),
    ("physics", "cora-pr"),
    ("physics", "cora-ts"),
    ("physics", "seadatanet"),
    ("physics", "wod"),
    ("eutrophication", "bgc"),
    ("eutrophication", "emodnet-chemistry"),
    ("eutrophication", "wod"),
]
PARAMS = dict(
    table="default",
    start="2000-01-01T00:00:00Z",
    end="2000-12-31T23:59:59Z",
    snapshot_date="2026-01-01T00:00:00Z",
    harmonization_date="2026-01-01T00:00:00Z",
)

pytestmark = pytest.mark.parametrize("group,name", NOTEBOOKS)


def path_of(group, name):
    return ROOT / "book" / "harmonization" / group / f"{name}.ipynb"


def load(group, name):
    return nbformat.read(path_of(group, name), as_version=4)


def tagged(nb, tag):
    cells = [c for c in nb.cells if tag in c.metadata.get("tags", [])]
    assert len(cells) == 1, f"expected one cell with tag '{tag}'"
    return cells[0]


def sql_of(nb):
    tree = ast.parse(tagged(nb, "sql").source)
    assert len(tree.body) == 1, "the sql cell must hold one statement"
    statement = tree.body[0]
    assert isinstance(statement, ast.Assign) and statement.targets[0].id == "SQL"
    return ast.literal_eval(statement.value)


def parsed(nb):
    return sqlglot.parse_one(sql_of(nb).format(**PARAMS), read="postgres")


def test_no_outputs(group, name):
    for cell in load(group, name).cells:
        if cell.cell_type == "code":
            assert cell.outputs == []
            assert cell.execution_count is None


def test_no_secret(group, name):
    text = path_of(group, name).read_text(encoding="utf-8")
    assert "eyJ" not in text
    assert "maris.nl" not in text


def test_first_cell_note(group, name):
    first = load(group, name).cells[0]
    assert first.cell_type == "markdown"
    assert "Not run against a live instance yet." in first.source


def test_config_cell(group, name, monkeypatch):
    source = tagged(load(group, name), "config").source
    for word in ("BEACON_URL", "BEACON_TABLE", "RuntimeError"):
        assert word in source
    assert "http" not in source
    monkeypatch.delenv("BEACON_URL", raising=False)
    monkeypatch.setenv("SNAPSHOT_DATE", "2026-01-01T00:00:00Z")
    with pytest.raises(RuntimeError, match="BEACON_URL"):
        exec(source, {})


def test_config_cell_needs_snapshot_date(group, name, monkeypatch):
    nb = load(group, name)
    source = tagged(nb, "config").source
    if "{snapshot_date}" not in sql_of(nb):
        assert "SNAPSHOT_DATE" not in source
        return
    monkeypatch.setenv("BEACON_URL", "placeholder")
    monkeypatch.delenv("SNAPSHOT_DATE", raising=False)
    with pytest.raises(RuntimeError, match="SNAPSHOT_DATE"):
        exec(source, {})


def test_sql_formats(group, name):
    sql = sql_of(load(group, name))
    fields = {field for _, field, _, _ in string.Formatter().parse(sql) if field is not None}
    assert fields <= set(PARAMS)
    assert {"table", "start", "end"} <= fields
    sql.format(**PARAMS)


def test_sql_parses(group, name):
    tree = parsed(load(group, name))
    assert isinstance(tree, exp.Select)
    assert [t.name for t in tree.find_all(exp.Table)] == ["default"]


def test_columns_match_old(group, name):
    tree = parsed(load(group, name))
    expected = json.loads((ROOT / "tests" / "expected_columns" / group / f"{name}.json").read_text())
    assert [e.alias_or_name for e in tree.expressions] == expected


def test_where_uses_source_columns(group, name):
    where = parsed(load(group, name)).args["where"]
    assert where is not None
    for column in where.find_all(exp.Column):
        assert not column.name.startswith(("COMMON_", "SOURCE_")), column.name


def test_loop_reports_failures(group, name, tmp_path, monkeypatch):
    nb = load(group, name)
    source = tagged(nb, "run").source
    for word in ("failed_years", "to_parquet", "sql_query", "SQL.format("):
        assert word in source

    written = []

    class Result:
        def __init__(self, sql):
            self.sql = sql

        def to_parquet(self, file_path):
            written.append(file_path)

    class Client:
        def sql_query(self, sql):
            if "'1950-01-01" in sql:
                raise RuntimeError("no data")
            return Result(sql)

    monkeypatch.chdir(tmp_path)
    scope = {
        "client": Client(),
        "SQL": sql_of(nb),
        "BEACON_TABLE": "default",
        "SNAPSHOT_DATE": "2026-01-01T00:00:00Z",
    }
    exec(source, scope)
    assert scope["failed_years"] == [1950]
    assert len(written) >= 76
    assert all(Path(p).name.endswith(".parquet") for p in written)
