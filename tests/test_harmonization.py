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
    assert "```{note}" not in first.source
    assert "```{warning}" not in first.source
    assert "## Known points" in first.source


def test_config_cell(group, name, monkeypatch):
    source = tagged(load(group, name), "config").source
    for word in ("BEACON_URL", "BEACON_TABLE", "RuntimeError"):
        assert word in source
    assert "http" not in source
    monkeypatch.delenv("BEACON_URL", raising=False)
    monkeypatch.setenv("SNAPSHOT_DATE", "2026-01-01T00:00:00Z")
    with pytest.raises(RuntimeError, match="BEACON_URL"):
        exec(source, {})


# One Beacon instance holds one table for each source.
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


def test_config_cell_sets_source_table(group, name, monkeypatch):
    source = tagged(load(group, name), "config").source
    table = TABLES[(group, name)]
    variable = f"BEACON_TABLE_{table.upper()}"
    monkeypatch.setenv("BEACON_URL", "placeholder")
    monkeypatch.setenv("SNAPSHOT_DATE", "2026-01-01T00:00:00Z")
    monkeypatch.delenv(variable, raising=False)
    scope = {}
    exec(source, scope)
    assert scope["BEACON_TABLE"] == table
    monkeypatch.setenv(variable, "other_name")
    scope = {}
    exec(source, scope)
    assert scope["BEACON_TABLE"] == "other_name"


def test_config_cell_needs_snapshot_date(group, name, monkeypatch):
    nb = load(group, name)
    source = tagged(nb, "config").source
    monkeypatch.setenv("BEACON_URL", "placeholder")
    monkeypatch.delenv("SNAPSHOT_DATE", raising=False)
    with pytest.raises(RuntimeError, match="SNAPSHOT_DATE"):
        exec(source, {})


def test_sql_formats(group, name):
    sql = sql_of(load(group, name))
    fields = {field for _, field, _, _ in string.Formatter().parse(sql) if field is not None}
    assert fields <= set(PARAMS)
    assert fields == set(PARAMS)
    sql.format(**PARAMS)


def test_sql_parses(group, name):
    tree = parsed(load(group, name))
    assert isinstance(tree, exp.Select)
    assert [t.name for t in tree.find_all(exp.Table)] == ["default"]


def changes_of(group, name):
    """Differences between the EOSC-Marine table and the Blue-Cloud source."""
    text = (ROOT / "tools" / "source_changes.json").read_text(encoding="utf-8")
    return json.loads(text)[f"{group}/{name}"]


def adapt_old(node, changes):
    """Apply the table differences to a select of the Blue-Cloud JSON query."""
    if "column" in node:
        if node["column"] in changes["absent"]:
            return None
        new_name = changes["rename"].get(node["column"])
        if new_name is None:
            return node
        return {"column": new_name, "alias": node.get("alias") or node["column"]}
    if "function" in node:
        args = [adapt_old(a, changes) for a in node.get("args") or []]
        kept = [a for a in args if a is not None]
        if len(kept) < len(args):
            assert node["function"] == "coalesce" and kept, node
            if len(kept) == 1:
                return {**kept[0], "alias": node.get("alias")}
        if node["function"] in changes["cast"]:
            target = {"value": changes["cast"][node["function"]], "alias": None}
            kept = [{"function": "try_arrow_cast", "args": [kept[0], target], "alias": None}]
        return {**node, "args": kept}
    return node


def expected_selects(group, name):
    changes = changes_of(group, name)
    selects = [adapt_old(s, changes) for s in expected_query(group, name)["select"]]
    return [s for s in selects if s is not None]


def test_columns_match_old(group, name):
    tree = parsed(load(group, name))
    absent = changes_of(group, name)["absent"]
    expected = json.loads((ROOT / "tests" / "expected_columns" / group / f"{name}.json").read_text())
    assert [e.alias_or_name for e in tree.expressions] == [c for c in expected if c not in absent]


def test_sql_has_no_absent_column(group, name):
    changes = changes_of(group, name)
    used = {c.name for c in parsed(load(group, name)).find_all(exp.Column)}
    assert not used & (set(changes["absent"]) | set(changes["rename"]))


def test_output_names_are_unique(group, name):
    names = [e.alias_or_name for e in parsed(load(group, name)).expressions]
    assert len(names) == len(set(names))


HARMONIZATION_DATE = "__HARMONIZATION_DATE__"


def number(value):
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value


def old_tree(node):
    """Canonical form of a select of the Blue-Cloud JSON query."""
    alias = node.get("alias")
    if "column" in node:
        return ("column", node["column"])
    if "function" in node:
        return ("function", node["function"].lower(), [old_tree(a) for a in node.get("args") or []])
    if alias == "COMMON_BDI_SNAPSHOT_DATE":
        return ("literal", PARAMS["snapshot_date"])
    if alias == "COMMON_BDI_MONOLITH_VERSION":
        return ("function", "beacon_version", [])
    if node["value"] == HARMONIZATION_DATE:
        return ("literal", PARAMS["harmonization_date"])
    return ("literal", number(node["value"]))


def sql_tree(node):
    """Canonical form of a SQL expression."""
    if isinstance(node, (exp.Alias, exp.Paren)):
        return sql_tree(node.this)
    if isinstance(node, exp.Column):
        return ("column", node.name)
    if isinstance(node, exp.Null):
        return ("literal", None)
    if isinstance(node, exp.Neg):
        return ("literal", -sql_tree(node.this)[1])
    if isinstance(node, exp.Literal):
        return ("literal", node.this if node.is_string else float(node.this))
    if isinstance(node, exp.Anonymous):
        return ("function", node.name.lower(), [sql_tree(a) for a in node.expressions])
    if isinstance(node, exp.Func):
        args = []
        for key in node.arg_types:
            value = node.args.get(key)
            for item in value if isinstance(value, list) else [value]:
                if isinstance(item, exp.Expression):
                    args.append(sql_tree(item))
        function = node.sql_names()[0].lower()
        # sqlglot reads btrim(x) as its TRIM node.
        return ("function", {"trim": "btrim"}.get(function, function), args)
    raise AssertionError(f"Unsupported SQL node: {node!r}")


def expected_query(group, name):
    return json.loads((ROOT / "tests" / "expected_queries" / group / f"{name}.json").read_text(encoding="utf-8"))


def test_expressions_match_old(group, name):
    tree = parsed(load(group, name))
    expected = expected_selects(group, name)
    assert len(tree.expressions) == len(expected)
    for new, old in zip(tree.expressions, expected):
        assert sql_tree(new) == old_tree(old), new.alias_or_name


def old_filter(node, selects):
    def column(column_name):
        return selects.get(column_name, ("column", column_name))

    if "or" in node:
        return ("or", [old_filter(f, selects) for f in node["or"]])
    if "is_not_null" in node:
        return ("is_not_null", column(node["is_not_null"]["column"]))
    return ("range", column(node["column"]), node["gt_eq"], node["lt_eq"])


def flatten(node, kind):
    node = node.unnest()
    if isinstance(node, kind):
        return flatten(node.left, kind) + flatten(node.right, kind)
    return [node]


def sql_filter(node):
    node = node.unnest()
    if isinstance(node, exp.Or):
        return ("or", [sql_filter(n) for n in flatten(node, exp.Or)])
    if isinstance(node, exp.Not) and isinstance(node.this, exp.Is):
        node = node.this
    elif not (isinstance(node, exp.Is) and node.args.get("negate")):
        raise AssertionError(f"Unsupported filter: {node.sql()}")
    if isinstance(node.expression, exp.Null):
        return ("is_not_null", sql_tree(node.this))
    raise AssertionError(f"Unsupported filter: {node.sql()}")


def test_filters_match_old(group, name):
    expected = expected_query(group, name)
    selects = {s["alias"]: old_tree(s) for s in expected_selects(group, name) if s.get("alias")}
    terms = flatten(parsed(load(group, name)).args["where"].this, exp.And)
    lower, upper, rest = terms[0], terms[1], terms[2:]
    assert isinstance(lower, exp.GTE) and isinstance(upper, exp.LTE)
    assert sql_tree(lower.left) == sql_tree(upper.left)
    found = [("range", sql_tree(lower.left), lower.right.this, upper.right.this)]
    found += [sql_filter(t) for t in rest]
    assert found == [old_filter(f, selects) for f in expected["filters"]]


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
