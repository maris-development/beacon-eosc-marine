import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from extract_old_columns import columns_from_source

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
