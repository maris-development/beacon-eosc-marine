"""List the output column names of a Blue-Cloud harmonization notebook.

The notebook builds its query with the JSON query builder of beacon-api.
This script reads the builder calls and returns the output names in order.
"""
import ast
import json
import sys

# Position of the alias argument for each builder call.
ALIAS_POSITION = {
    "add_select_column": 1,
    "add_select_coalesced": 1,
    "SelectColumn": 1,
    "SelectLiteral": 1,
    "SelectFunction": 2,
    "coalesce": 1,
    "try_cast_to_type": 2,
    "map_pressure_to_depth": 2,
}
COLUMN_CALLS = {"add_select_column", "SelectColumn"}


def _call_name(call: ast.Call) -> str:
    func = call.func
    return func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")


def _output_name(call: ast.Call) -> str:
    name = _call_name(call)
    if name not in ALIAS_POSITION:
        raise ValueError(f"line {call.lineno}: unknown select call '{name}'")
    alias = None
    for keyword in call.keywords:
        if keyword.arg == "alias":
            alias = keyword.value
    position = ALIAS_POSITION[name]
    if alias is None and len(call.args) > position:
        alias = call.args[position]
    if alias is None and name in COLUMN_CALLS:
        alias = call.args[0]
    if not isinstance(alias, ast.Constant) or not isinstance(alias.value, str):
        raise ValueError(f"line {call.lineno}: '{name}' has no output name")
    return alias.value


def columns_from_source(source: str) -> list[str]:
    """Return the output column names of the builder calls in `source`."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node)
        if name in ("add_select_column", "add_select_coalesced"):
            found.append((node.end_lineno, node.end_col_offset, _output_name(node)))
        elif name == "add_select":
            found.append((node.end_lineno, node.end_col_offset, _output_name(node.args[0])))
    # A later call in a method chain ends at a later position.
    return [name for _, _, name in sorted(found)]


def columns_from_notebook(path: str) -> list[str]:
    """Return the output column names of the notebook at `path`."""
    with open(path, encoding="utf-8") as handle:
        notebook = json.load(handle)
    lines = []
    for cell in notebook["cells"]:
        if cell["cell_type"] != "code":
            continue
        for line in "".join(cell["source"]).splitlines():
            lines.append("" if line.lstrip().startswith(("%", "!")) else line)
    return columns_from_source("\n".join(lines))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: python tools/extract_old_columns.py <old.ipynb> <out.json>")
    columns = columns_from_notebook(sys.argv[1])
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as handle:
        json.dump(columns, handle, indent=1)
        handle.write("\n")
